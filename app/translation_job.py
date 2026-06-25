"""
translation_job.py
-------------------
Laczy pdf_processor (ekstrakcja/OCR/budowa PDF) z translation_engine (tlumaczenie)
w jeden przebieg - odpowiednik logiki z PDFFileManager.translateSelectedPDF w oryginale.

Ten modul NIE zawiera kodu GUI - moze byc wywolany z dowolnego wątku w tle.
"""

from __future__ import annotations

from enum import Enum
from pathlib import Path
from typing import Optional

import fitz

from . import pdf_processor
from .pdf_processor import ProgressInfo, ProgressCallback, CancelCheck, CancelledError
from .translation_engine import LocalTranslator


class TranslationMode(str, Enum):
    TEXT = "text"            # PDF z tekstem - tlumaczenie bez OCR
    OCR_AND_TRANSLATE = "ocr"        # Skan - OCR, potem tlumaczenie
    OCR_ONLY = "ocr_only"    # Tylko OCR, bez tlumaczenia


def run_translation_job(
    input_pdf: Path,
    output_pdf: Path,
    mode: TranslationMode,
    translator: Optional[LocalTranslator],
    target_language_name: str = "polski",
    ocr_languages: str = "pol+eng",
    progress_cb: Optional[ProgressCallback] = None,
    is_cancelled: Optional[CancelCheck] = None,
) -> None:
    """
    Wykonuje cala operacje: wczytanie PDF -> (OCR) -> (tlumaczenie) -> zapis nowego PDF.
    Rzuca CancelledError, jesli is_cancelled() zwrocilo True w trakcie pracy.
    """

    def _check_cancel():
        if is_cancelled and is_cancelled():
            raise CancelledError()

    doc = fitz.open(str(input_pdf))
    try:
        total_pages = max(doc.page_count, 1)
        page_sizes = pdf_processor.get_all_page_sizes(doc)

        if progress_cb:
            progress_cb(ProgressInfo(0.0, 0, total_pages))

        # --- Krok 1: ekstrakcja tekstu (natywny albo OCR jako fallback / wymuszony) ---
        page_texts: list[str] = []
        for i in range(doc.page_count):
            _check_cancel()
            if mode == TranslationMode.OCR_ONLY:
                text = pdf_processor.ocr_page_text(doc, i, languages=ocr_languages)
            else:
                native = pdf_processor.extract_page_text(doc, i)
                if native.strip():
                    text = native
                elif mode == TranslationMode.OCR_AND_TRANSLATE:
                    text = pdf_processor.ocr_page_text(doc, i, languages=ocr_languages)
                else:
                    text = native  # mode TEXT, strona bez tekstu -> zostanie pusta
            page_texts.append(text)

        # --- Krok 2: tlumaczenie (pomijane w trybie "tylko OCR") ---
        if mode == TranslationMode.OCR_ONLY:
            final_pages = page_texts
            for i in range(len(final_pages)):
                _check_cancel()
                frac = (i + 1) / total_pages
                if progress_cb:
                    progress_cb(ProgressInfo(frac, i + 1, total_pages))
        else:
            if translator is None:
                raise RuntimeError("Brak skonfigurowanego silnika tlumaczenia.")
            final_pages = []
            for i, page_text in enumerate(page_texts):
                _check_cancel()
                stripped = page_text.strip()
                if not stripped:
                    final_pages.append("")
                else:
                    chunks = pdf_processor.chunk_text(page_text, max_characters=600)
                    translated_chunks = []
                    for chunk in chunks:
                        _check_cancel()
                        try:
                            translated_chunks.append(
                                translator.translate_chunk(chunk, target_language_name)
                            )
                        except CancelledError:
                            raise
                        except Exception:
                            # Jesli tlumaczenie fragmentu zawiedzie - wstaw oryginal,
                            # zamiast przerywac cale tlumaczenie ksiazki.
                            translated_chunks.append(chunk)
                    final_pages.append("\n".join(translated_chunks))

                frac = (i + 1) / total_pages
                if progress_cb:
                    progress_cb(ProgressInfo(frac, i + 1, total_pages))

        # --- Krok 3: zapis nowego PDF ---
        _check_cancel()
        pdf_processor.build_pdf_from_translated_pages(
            final_pages, page_sizes, output_pdf, is_cancelled=is_cancelled
        )
    finally:
        doc.close()
