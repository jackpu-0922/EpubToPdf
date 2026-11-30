import os
import shutil
import subprocess
import sys
from pathlib import Path
from tkinter import Tk, messagebox


# ---------------------------------------------------------
# 使用者設定
# ---------------------------------------------------------

# False：同名 PDF 已存在時略過
# True：刪除舊 PDF，再重新轉換
OVERWRITE_EXISTING = False

# PDF 紙張大小，例如 a4、a5、letter
PDF_PAPER_SIZE = "a4"

# PDF 預設字型大小
PDF_FONT_SIZE = "12"

# PDF 邊界，Calibre 使用 point 作為單位
PDF_MARGIN_LEFT = "36"
PDF_MARGIN_RIGHT = "36"
PDF_MARGIN_TOP = "36"
PDF_MARGIN_BOTTOM = "36"


# ---------------------------------------------------------
# 畫面訊息
# ---------------------------------------------------------

def show_message(title, content, error=False):
    """
    顯示置頂訊息視窗。
    """

    root = Tk()
    root.withdraw()

    try:
        root.attributes("-topmost", True)

        if error:
            messagebox.showerror(
                title,
                content,
                parent=root,
            )
        else:
            messagebox.showinfo(
                title,
                content,
                parent=root,
            )
    finally:
        root.destroy()


# ---------------------------------------------------------
# 尋找 Calibre
# ---------------------------------------------------------

def find_ebook_convert():
    """
    尋找 ebook-convert.exe。

    封裝後：
        從 PyInstaller 解壓出的 calibre 資料夾尋找。

    開發測試時：
        從本機 Calibre 安裝位置尋找。
    """

    # PyInstaller 封裝後的執行環境
    if getattr(sys, "frozen", False):
        bundle_root = Path(sys._MEIPASS)

        bundled_converter = (
            bundle_root
            / "calibre"
            / "ebook-convert.exe"
        )

        if bundled_converter.is_file():
            return bundled_converter

    # 如果 ebook-convert 已加入 Windows PATH
    converter_in_path = shutil.which("ebook-convert")

    if converter_in_path:
        return Path(converter_in_path)

    # Calibre 常見安裝位置
    possible_paths = [
        Path(
            os.environ.get(
                "ProgramFiles",
                r"C:\Program Files",
            )
        )
        / "Calibre2"
        / "ebook-convert.exe",

        Path(
            os.environ.get(
                "ProgramFiles(x86)",
                r"C:\Program Files (x86)",
            )
        )
        / "Calibre2"
        / "ebook-convert.exe",
    ]

    for converter_path in possible_paths:
        if converter_path.is_file():
            return converter_path

    return None


# ---------------------------------------------------------
# 建立 Calibre 執行環境
# ---------------------------------------------------------

def create_calibre_environment():
    """
    建立獨立的 Calibre 設定資料夾，
    避免依賴使用者原有的 Calibre 設定。
    """

    environment = os.environ.copy()

    local_app_data = Path(
        os.environ.get(
            "LOCALAPPDATA",
            str(Path.home()),
        )
    )

    config_directory = (
        local_app_data
        / "EpubToPdf"
        / "calibre-config"
    )

    config_directory.mkdir(
        parents=True,
        exist_ok=True,
    )

    environment["CALIBRE_CONFIG_DIRECTORY"] = str(
        config_directory
    )

    return environment


# ---------------------------------------------------------
# 單本 EPUB 轉換
# ---------------------------------------------------------

def convert_epub(epub_file, converter):
    """
    將單一本 EPUB 轉成同名 PDF。
    """

    epub_path = Path(epub_file).resolve()

    if not epub_path.exists():
        return {
            "status": "failed",
            "message": f"找不到檔案：{epub_path}",
        }

    if not epub_path.is_file():
        return {
            "status": "skipped",
            "message": f"略過資料夾：{epub_path}",
        }

    if epub_path.suffix.lower() != ".epub":
        return {
            "status": "skipped",
            "message": f"略過非 EPUB 檔案：{epub_path.name}",
        }

    # 將 .epub 替換成 .pdf，主檔名保持不變
    pdf_path = epub_path.with_suffix(".pdf")

    if pdf_path.exists():
        if OVERWRITE_EXISTING:
            try:
                pdf_path.unlink()
            except OSError as error:
                return {
                    "status": "failed",
                    "message": (
                        f"無法刪除既有 PDF：{pdf_path.name}\n"
                        f"{error}"
                    ),
                }
        else:
            return {
                "status": "skipped",
                "message": (
                    f"同名 PDF 已存在，已略過："
                    f"{pdf_path.name}"
                ),
            }

    command = [
        str(converter),
        str(epub_path),
        str(pdf_path),

        "--paper-size",
        PDF_PAPER_SIZE,

        "--pdf-default-font-size",
        PDF_FONT_SIZE,

        "--pdf-page-margin-left",
        PDF_MARGIN_LEFT,

        "--pdf-page-margin-right",
        PDF_MARGIN_RIGHT,

        "--pdf-page-margin-top",
        PDF_MARGIN_TOP,

        "--pdf-page-margin-bottom",
        PDF_MARGIN_BOTTOM,
    ]

    environment = create_calibre_environment()

    try:
        completed_process = subprocess.run(
            command,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=environment,
            creationflags=getattr(
                subprocess,
                "CREATE_NO_WINDOW",
                0,
            ),
        )

    except Exception as error:
        return {
            "status": "failed",
            "message": (
                f"無法啟動轉檔程式：{epub_path.name}\n"
                f"{error}"
            ),
        }

    if (
        completed_process.returncode == 0
        and pdf_path.exists()
    ):
        return {
            "status": "success",
            "message": f"轉換完成：{pdf_path.name}",
        }

    error_output = completed_process.stderr.strip()

    if not error_output:
        error_output = completed_process.stdout.strip()

    if not error_output:
        error_output = (
            "Calibre 沒有提供詳細錯誤訊息。"
        )

    # 避免錯誤視窗內容太長
    if len(error_output) > 3000:
        error_output = error_output[-3000:]

    return {
        "status": "failed",
        "message": (
            f"轉換失敗：{epub_path.name}\n"
            f"{error_output}"
        ),
    }


# ---------------------------------------------------------
# 主程式
# ---------------------------------------------------------

def main():
    """
    接收拖曳到 EXE 上的檔案路徑。
    """

    # sys.argv[0] 是程式本身
    # sys.argv[1:] 是拖曳進來的檔案
    input_files = sys.argv[1:]

    if not input_files:
        show_message(
            "EPUB 轉 PDF",
            "請選取一個或多個 EPUB 檔案，"
            "再拖曳到本程式圖示上。",
        )
        return

    converter = find_ebook_convert()

    if converter is None:
        show_message(
            "找不到 Calibre 轉檔元件",
            "程式內找不到 ebook-convert.exe。\n\n"
            "請確認建置時已將完整 Calibre 資料夾"
            "封裝進 EXE。",
            error=True,
        )
        return

    successful_results = []
    skipped_results = []
    failed_results = []

    for input_file in input_files:
        result = convert_epub(
            input_file,
            converter,
        )

        if result["status"] == "success":
            successful_results.append(
                result["message"]
            )

        elif result["status"] == "skipped":
            skipped_results.append(
                result["message"]
            )

        else:
            failed_results.append(
                result["message"]
            )

    report_sections = []

    if successful_results:
        report_sections.append(
            "【轉換完成】\n"
            + "\n".join(successful_results)
        )

    if skipped_results:
        report_sections.append(
            "【已略過】\n"
            + "\n".join(skipped_results)
        )

    if failed_results:
        report_sections.append(
            "【轉換失敗】\n"
            + "\n\n".join(failed_results)
        )

    final_report = "\n\n".join(report_sections)

    show_message(
        "EPUB 轉 PDF 結果",
        final_report,
        error=bool(failed_results),
    )


if __name__ == "__main__":
    main()