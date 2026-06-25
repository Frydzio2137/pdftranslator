"""
pdf_processor.py
----------------
Odpowiada za:
  1. Wczytanie PDF i wyciagniecie tekstu z kazdej strony (PyMuPDF / fitz).
  2. OCR stron, ktore nie maja tekstu (skany) - przez ocr_engine.py.
  3. Podzial tekstu na kawalki do tlumaczenia (jak w oryginale: ~600 znakow).
  4. Zlozenie przetlumaczonego tekstu w nowy plik PDF, z automatycznym
     przelewaniem tekstu na kolejne strony, gdy nie miesci sie na jednej.

To jest odpowiednik logiki z PDFTranslator (Swift) - tej samej koncepcji,
ale zaimplementowanej w 100% przenosnych bibliotekach (dziala identycznie
na Windows i macOS).
"""

from __future__ import annotations

import io
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, List, Optional

import fitz  # PyMuPDF
from PIL import Image

from . import ocr_engine

DEFAULT_PAGE_WIDTH = 595.2   # A4 w punktach (fallback, jesli PDF nie ma sensownego rozmiaru)
DEFAULT_PAGE_HEIGHT = 841.8

FONT_NAME = "helv"  # wbudowana czcionka Helvetica (dostepna w PyMuPDF bez dolaczania plikow)
FONT_SIZE = 11
MARGIN = 36  # punkty (ok. 1.27 cm), tak jak w oryginale


@dataclass
class ProgressInfo:
    fraction: float
    page_index: int
    total_pages: int


ProgressCallback = Callable[[ProgressInfo], None]
CancelCheck = Callable[[], bool]


class CancelledError(Exception):
    pass


def chunk_text(text: str, max_characters: int = 600) -> List[str]:
    """Dzieli tekst na kawalki maks. ~600 znakow, starajac sie nie rozrywac akapitow."""
    chunk_size = max(500, min(max_characters, 600))
    if len(text) <= chunk_size:
        return [text] if text else []

    paragraphs = text.split("\n")
    chunks: List[str] = []
    current = ""
    for p in paragraphs:
        candidate = p if not current else f"{current}\n{p}"
        if len(candidate) > chunk_size:
            if current:
                chunks.append(current)
            current = p
        else:
            current = candidate
    if current:
        chunks.append(current)
    return chunks


def _page_size(doc: fitz.Document, page_index: int = 0) -> tuple[float, float]:
    try:
        page = doc[page_index]
        rect = page.rect
        if rect.width > 0.1 and rect.height > 0.1:
            return rect.width, rect.height
    except Exception:
        pass
    return DEFAULT_PAGE_WIDTH, DEFAULT_PAGE_HEIGHT


def extract_page_text(doc: fitz.Document, page_index: int) -> str:
    """Wyciaga natywny tekst ze strony (bez OCR)."""
    page = doc[page_index]
    return page.get_text() or ""


def ocr_page_text(doc: fitz.Document, page_index: int, languages: str = "pol+eng", dpi: int = 250) -> str:
    """Renderuje strone jako obraz i wykonuje na niej OCR."""
    page = doc[page_index]
    pix = page.get_pixmap(dpi=dpi)
    img = Image.open(io.BytesIO(pix.tobytes("png")))
    return ocr_engine.ocr_image(img, languages=languages)


class _FitMeasurer:
    """
    Pomocnik do mierzenia, czy dany tekst zmiesci sie w danym prostokacie.
    Trzyma jeden, wielokrotnie uzywany dokument-szkic (zamiast tworzyc nowy
    dokument PyMuPDF przy kazdej probie wyszukiwania binarnego) - duzo szybsze
    przy tlumaczeniu calych ksiazek.
    """

    def __init__(self, rect: fitz.Rect, fontname: str = FONT_NAME):
        self.rect = rect
        self.fontname = fontname
        self._scratch = fitz.open()
        self._scratch.new_page(width=rect.width + 2 * MARGIN, height=rect.height + 2 * MARGIN)
        self._local_rect = fitz.Rect(MARGIN, MARGIN, MARGIN + rect.width, MARGIN + rect.height)

    def fits(self, text: str, fontsize: float) -> bool:
        # Usuwamy poprzednia strone-szkic i tworzymy nowa, czysta - insert_textbox
        # dopisuje tresc do strony, wiec kazda proba potrzebuje "czystej karty".
        self._scratch.delete_page(0)
        page = self._scratch.new_page(
            width=self.rect.width + 2 * MARGIN, height=self.rect.height + 2 * MARGIN
        )
        rc = page.insert_textbox(
            self._local_rect, text, fontsize=fontsize, fontname=self.fontname, align=0
        )
        return rc >= 0

    def close(self):
        self._scratch.close()


def _max_fitting_prefix(remaining: str, measurer: "_FitMeasurer", fontsize: float) -> int:
    """Szuka (binarnie) najdluzszego prefiksu 'remaining', ktory zmiesci sie w prostokacie."""
    if not remaining:
        return 0
    lo, hi = 1, len(remaining)
    best = 0
    # Szybka sciezka: caly tekst sie miesci
    if measurer.fits(remaining, fontsize):
        return len(remaining)
    while lo <= hi:
        mid = (lo + hi) // 2
        if measurer.fits(remaining[:mid], fontsize):
            best = mid
            lo = mid + 1
        else:
            hi = mid - 1
    if best == 0:
        # Nawet jeden znak/slowo sie nie miesci (bardzo mala strona) -
        # wez przynajmniej kawalek, zeby nie zapetlic sie w nieskonczonosc.
        best = min(40, len(remaining))
    return best


def _flow_text_into_pages(
    out_doc: fitz.Document,
    text: str,
    page_width: float,
    page_height: float,
    fontsize: float = FONT_SIZE,
    is_cancelled: Optional[CancelCheck] = None,
) -> None:
    """Wstawia 'text' do out_doc, tworzac tyle nowych stron, ile potrzeba."""
    text = text.strip()
    if not text:
        out_doc.new_page(width=page_width, height=page_height)
        return

    rect = fitz.Rect(0, 0, page_width - 2 * MARGIN, page_height - 2 * MARGIN)
    remaining = text

    measurer = _FitMeasurer(rect)
    try:
        while remaining:
            if is_cancelled and is_cancelled():
                raise CancelledError()
            take = _max_fitting_prefix(remaining, measurer, fontsize)
            chunk = remaining[:take]
            remaining = remaining[take:].lstrip("\n")

            page = out_doc.new_page(width=page_width, height=page_height)
            page_rect = fitz.Rect(MARGIN, MARGIN, page_width - MARGIN, page_height - MARGIN)
            page.insert_textbox(page_rect, chunk, fontsize=fontsize, fontname=FONT_NAME, align=0)
    finally:
        measurer.close()


def build_pdf_from_translated_pages(
    translated_pages: List[str],
    page_sizes: List[tuple[float, float]],
    output_path: Path,
    is_cancelled: Optional[CancelCheck] = None,
) -> None:
    """Tworzy nowy PDF z przetlumaczonego tekstu, strona po stronie (z auto-przelewaniem)."""
    out_doc = fitz.open()
    try:
        for idx, text in enumerate(translated_pages):
            if is_cancelled and is_cancelled():
                raise CancelledError()
            w, h = page_sizes[idx] if idx < len(page_sizes) else (DEFAULT_PAGE_WIDTH, DEFAULT_PAGE_HEIGHT)
            _flow_text_into_pages(out_doc, text, w, h, is_cancelled=is_cancelled)
        out_doc.save(str(output_path))
    finally:
        out_doc.close()


def get_all_page_sizes(doc: fitz.Document) -> List[tuple[float, float]]:
    return [_page_size(doc, i) for i in range(doc.page_count)]
