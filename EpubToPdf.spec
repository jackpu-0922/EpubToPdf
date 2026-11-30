# -*- mode: python ; coding: utf-8 -*-

from pathlib import Path


# ---------------------------------------------------------
# 專案位置
# ---------------------------------------------------------

project_directory = Path(SPECPATH)

main_script = (
    project_directory
    / "epub_to_pdf.py"
)


# ---------------------------------------------------------
# Calibre 安裝位置
# ---------------------------------------------------------

calibre_directory = Path(
    r"C:\Program Files\Calibre2"
)

ebook_convert = (
    calibre_directory
    / "ebook-convert.exe"
)


# ---------------------------------------------------------
# 建置前檢查
# ---------------------------------------------------------

if not main_script.is_file():
    raise FileNotFoundError(
        f"找不到主程式：{main_script}"
    )

if not calibre_directory.is_dir():
    raise FileNotFoundError(
        f"找不到 Calibre 資料夾："
        f"{calibre_directory}"
    )

if not ebook_convert.is_file():
    raise FileNotFoundError(
        f"找不到 Calibre 轉檔程式："
        f"{ebook_convert}"
    )


# ---------------------------------------------------------
# 附加完整 Calibre 資料夾
# ---------------------------------------------------------

added_data = [
    (
        str(calibre_directory),
        "calibre",
    ),
]


# ---------------------------------------------------------
# 分析 Python 程式
# ---------------------------------------------------------

a = Analysis(
    [str(main_script)],
    pathex=[str(project_directory)],
    binaries=[],
    datas=added_data,
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)


# ---------------------------------------------------------
# 建立 Python 模組封裝
# ---------------------------------------------------------

pyz = PYZ(
    a.pure,
)


# ---------------------------------------------------------
# 建立單一 Windows EXE
# ---------------------------------------------------------

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="EpubToPdf",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
)