"""
ocr_engine.py
-------------
OCR oparty na Tesseract (zamiast macOS-owego Vision z oryginalnej wersji).
Tesseract jest darmowy, dziala offline i identycznie na Windows i macOS.

W wersji spakowanej (PyInstaller) szukamy binarki Tesseract dolaczonej
do programu w folderze 'tesseract' obok pliku .exe. Jesli jej nie znajdziemy
(np. uruchamiamy z kodu zrodlowego na macOS w trakcie developmentu),
korzystamy z systemowej instalacji Tesseract (np. zainstalowanej przez
'brew install tesseract' na macOS).
"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Optional

from PIL import Image


def _is_frozen() -> bool:
    """True, jesli kod jest uruchomiony jako spakowany .exe (PyInstaller)."""
    return getattr(sys, "frozen", False)


def _bundle_root() -> Path:
    """Folder, w ktorym znajduje sie spakowana aplikacja (lub kod zrodlowy)."""
    if _is_frozen():
        # PyInstaller onefile: pliki dolaczone przez --add-data trafiaja do sys._MEIPASS
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    return Path(__file__).resolve().parent.parent


def configure_tesseract() -> Optional[str]:
    """
    Konfiguruje pytesseract tak, aby uzywal dolaczonej binarki (Windows) lub
    systemowej (macOS/Linux, podczas developmentu).
    Zwraca sciezke do uzywanej binarki (do logow/diagnostyki) albo None.
    """
    import pytesseract

    root = _bundle_root()

    candidates = [
        root / "tesseract" / "tesseract.exe",          # Windows, spakowane
        root / "tesseract" / "tesseract",               # Linux/macOS, spakowane
    ]

    for candidate in candidates:
        if candidate.exists():
            pytesseract.pytesseract.tesseract_cmd = str(candidate)
            tessdata_dir = candidate.parent / "tessdata"
            if tessdata_dir.exists():
                os.environ["TESSDATA_PREFIX"] = str(tessdata_dir)
            return str(candidate)

    # Brak dolaczonej binarki -> licz na systemowy PATH (np. brew install tesseract na Macu,
    # albo apt install tesseract-ocr na Linuxie). Nie ustawiamy tesseract_cmd - pytesseract
    # sam znajdzie 'tesseract' w PATH.
    return None


def ocr_image(image: Image.Image, languages: str = "pol+eng") -> str:
    """
    Wykonuje OCR na obrazie PIL i zwraca rozpoznany tekst.
    languages: kody jezykow Tesseract oddzielone '+', np. 'pol+eng'.
    """
    import pytesseract

    try:
        text = pytesseract.image_to_string(image, lang=languages)
    except pytesseract.TesseractError:
        # Fallback: jezyk moze nie byc zainstalowany - sprobuj samego angielskiego
        text = pytesseract.image_to_string(image, lang="eng")
    return text.strip()
