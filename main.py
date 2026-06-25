#!/usr/bin/env python3
"""
main.py
-------
Punkt startowy aplikacji PDF Translator (wersja cross-platform: Windows + macOS).

Uruchomienie podczas developmentu:
    python main.py

Do budowy pliku .exe sluzy PyInstaller (zobacz pdf_translator.spec i README.md).
"""

from app.main_window import run_app

if __name__ == "__main__":
    run_app()
