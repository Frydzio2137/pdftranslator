# -*- mode: python ; coding: utf-8 -*-
#
# pdf_translator.spec
# --------------------
# Specyfikacja PyInstaller. Buduje wersje "onedir" (folder z .exe i wszystkimi
# zaleznosciami) - lepsze niz "onefile" przy duzym modelu AI (kilka GB),
# bo program nie musi rozpakowywac calego modelu do folderu tymczasowego
# przy KAZDYM starcie.
#
# Uzycie (z poziomu glownego folderu projektu):
#   pyinstaller pdf_translator.spec
#
# Wynik trafia do: dist/PDF-Translator/  (ten folder pakuje potem installer.iss)
#
# WAZNE: przed budowaniem upewnij sie, ze:
#   - models/  zawiera plik .gguf z modelem (zobacz models/README.md)
#   - tesseract/ zawiera przenosna instalacje Tesseract dla Windows
#     (zobacz README.md, sekcja "Przygotowanie skladnikow")

from pathlib import Path
from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs

block_cipher = None
PROJECT_ROOT = Path(".").resolve()

datas = []
binaries = []

# llama-cpp-python rozprowadza skompilowana biblioteke (.dll/.so) jako dane pakietu
datas += collect_data_files("llama_cpp")
binaries += collect_dynamic_libs("llama_cpp")

# Model AI (.gguf) - dolaczony do programu, zeby dzialal w 100% offline
models_dir = PROJECT_ROOT / "models"
if models_dir.exists():
    for f in models_dir.glob("*.gguf"):
        datas.append((str(f), "models"))

# Przenosna instalacja Tesseract OCR (binarka + dane jezykowe pol/eng)
tesseract_dir = PROJECT_ROOT / "tesseract"
if tesseract_dir.exists():
    for f in tesseract_dir.rglob("*"):
        if f.is_file():
            rel_parent = f.relative_to(PROJECT_ROOT).parent
            datas.append((str(f), str(rel_parent)))

a = Analysis(
    ["main.py"],
    pathex=[str(PROJECT_ROOT)],
    binaries=binaries,
    datas=datas,
    hiddenimports=["llama_cpp"],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    cipher=block_cipher,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="PDF-Translator",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,  # bez czarnego okna konsoli w tle
    icon=str(PROJECT_ROOT / "resources" / "icon.ico") if (PROJECT_ROOT / "resources" / "icon.ico").exists() else None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    name="PDF-Translator",
)
