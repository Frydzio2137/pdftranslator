"""
main_window.py
--------------
Glowne okno aplikacji (PySide6). Odpowiednik ContentView.swift z oryginalu:
  - ekran wyboru trybu (tekst / OCR+tlumaczenie / tylko OCR)
  - wybor pliku PDF
  - ekran "gotowe do startu" + wybor miejsca zapisu
  - pasek postepu w trakcie tlumaczenia
  - otwarcie wynikowego PDF po zakonczeniu
"""

from __future__ import annotations

import os
import subprocess
import sys
import traceback
from pathlib import Path
from typing import Optional

from PySide6.QtCore import Qt, QThread, Signal, Slot
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from .pdf_processor import ProgressInfo, CancelledError
from .translation_engine import LocalTranslator, EngineConfig, ModelNotFoundError
from .translation_job import TranslationMode, run_translation_job
from .styles import DARK_PURPLE_BLUE_QSS
from . import ocr_engine


def default_model_path() -> Path:
    """Sciezka, w ktorej program szuka pliku modelu .gguf (folder 'models' obok aplikacji)."""
    if getattr(sys, "frozen", False):
        base = Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    else:
        base = Path(__file__).resolve().parent.parent
    models_dir = base / "models"
    if models_dir.exists():
        for f in sorted(models_dir.glob("*.gguf")):
            return f
    return models_dir / "model.gguf"


def open_file_with_default_app(path: Path) -> None:
    try:
        if sys.platform.startswith("win"):
            os.startfile(str(path))  # type: ignore[attr-defined]
        elif sys.platform == "darwin":
            subprocess.run(["open", str(path)], check=False)
        else:
            subprocess.run(["xdg-open", str(path)], check=False)
    except Exception:
        pass  # nieotwarcie pliku automatycznie nie jest bledem krytycznym


class TranslationWorker(QThread):
    """Wykonuje tlumaczenie w tle, zeby nie blokowac interfejsu."""

    progress = Signal(float, int, int)
    finished_ok = Signal(str)       # przekazuje sciezke do wynikowego pliku
    finished_error = Signal(str)

    def __init__(
        self,
        input_pdf: Path,
        output_pdf: Path,
        mode: TranslationMode,
        translator: Optional[LocalTranslator],
        parent=None,
    ):
        super().__init__(parent)
        self.input_pdf = input_pdf
        self.output_pdf = output_pdf
        self.mode = mode
        self.translator = translator
        self._cancel_requested = False

    def request_cancel(self):
        self._cancel_requested = True

    def _is_cancelled(self) -> bool:
        return self._cancel_requested

    def run(self):
        try:
            def on_progress(info: ProgressInfo):
                self.progress.emit(info.fraction, info.page_index, info.total_pages)

            run_translation_job(
                input_pdf=self.input_pdf,
                output_pdf=self.output_pdf,
                mode=self.mode,
                translator=self.translator,
                progress_cb=on_progress,
                is_cancelled=self._is_cancelled,
            )
            self.finished_ok.emit(str(self.output_pdf))
        except CancelledError:
            self.finished_error.emit("__CANCELLED__")
        except ModelNotFoundError as e:
            self.finished_error.emit(str(e))
        except Exception as e:
            traceback.print_exc()
            self.finished_error.emit(str(e))


class ModeButton(QPushButton):
    def __init__(self, text: str, parent=None):
        super().__init__(text, parent)
        self.setObjectName("ModeButton")
        self.setMinimumHeight(56)
        self.setCursor(Qt.PointingHandCursor)


def card_frame() -> QFrame:
    frame = QFrame()
    frame.setObjectName("CardFrame")
    return frame


class MainMenuPage(QWidget):
    """Ekran startowy: wybor trybu tlumaczenia."""

    mode_chosen = Signal(TranslationMode)

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 40, 40, 40)
        layout.setSpacing(18)

        title = QLabel("PDF Translator")
        title.setObjectName("HeaderTitle")
        title.setAlignment(Qt.AlignCenter)

        subtitle = QLabel("Wybierz tryb, a potem dokument PDF do przetlumaczenia")
        subtitle.setObjectName("HeaderSubtitle")
        subtitle.setAlignment(Qt.AlignCenter)

        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addSpacing(20)

        btn_text = ModeButton("📄  Tlumaczenie PDF (tekst)")
        btn_ocr = ModeButton("🔍  Tlumaczenie PDF (OCR – skan)")
        btn_ocr_only = ModeButton("🔎  Tylko OCR (bez tlumaczenia)")

        btn_text.clicked.connect(lambda: self.mode_chosen.emit(TranslationMode.TEXT))
        btn_ocr.clicked.connect(lambda: self.mode_chosen.emit(TranslationMode.OCR_AND_TRANSLATE))
        btn_ocr_only.clicked.connect(lambda: self.mode_chosen.emit(TranslationMode.OCR_ONLY))

        layout.addWidget(btn_text)
        layout.addWidget(btn_ocr)
        layout.addWidget(btn_ocr_only)
        layout.addStretch(1)


class TranslationPage(QWidget):
    """Ekran: wybor pliku, postep tlumaczenia, wynik."""

    back_to_menu = Signal()

    def __init__(self, translator: Optional[LocalTranslator], parent=None):
        super().__init__(parent)
        self.translator = translator
        self.mode: Optional[TranslationMode] = None
        self.selected_pdf: Optional[Path] = None
        self.worker: Optional[TranslationWorker] = None

        outer = QVBoxLayout(self)
        outer.setContentsMargins(40, 30, 40, 30)
        outer.setSpacing(16)

        top_bar = QHBoxLayout()
        back_btn = QPushButton("←  Wroc do menu")
        back_btn.setObjectName("SecondaryButton")
        back_btn.setCursor(Qt.PointingHandCursor)
        back_btn.clicked.connect(self._on_back)
        top_bar.addWidget(back_btn)
        top_bar.addStretch(1)
        outer.addLayout(top_bar)

        self.title_label = QLabel("Tlumaczenie")
        self.title_label.setObjectName("HeaderTitle")
        outer.addWidget(self.title_label)

        self.card = card_frame()
        card_layout = QVBoxLayout(self.card)
        card_layout.setContentsMargins(24, 24, 24, 24)
        card_layout.setSpacing(14)

        self.file_label = QLabel("Brak wybranego pliku")
        self.file_label.setObjectName("StatusLabel")
        self.file_label.setWordWrap(True)
        card_layout.addWidget(self.file_label)

        self.choose_btn = QPushButton("Wybierz plik PDF…")
        self.choose_btn.setObjectName("PrimaryButton")
        self.choose_btn.setCursor(Qt.PointingHandCursor)
        self.choose_btn.clicked.connect(self._choose_pdf)
        card_layout.addWidget(self.choose_btn)

        self.start_btn = QPushButton("▶  Rozpocznij tlumaczenie")
        self.start_btn.setObjectName("PrimaryButton")
        self.start_btn.setCursor(Qt.PointingHandCursor)
        self.start_btn.setEnabled(False)
        self.start_btn.clicked.connect(self._start_translation)
        card_layout.addWidget(self.start_btn)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setVisible(False)
        card_layout.addWidget(self.progress_bar)

        self.progress_label = QLabel("")
        self.progress_label.setObjectName("StatusLabel")
        self.progress_label.setVisible(False)
        card_layout.addWidget(self.progress_label)

        self.cancel_btn = QPushButton("Przerwij")
        self.cancel_btn.setObjectName("DangerButton")
        self.cancel_btn.setCursor(Qt.PointingHandCursor)
        self.cancel_btn.setVisible(False)
        self.cancel_btn.clicked.connect(self._cancel_translation)
        card_layout.addWidget(self.cancel_btn)

        self.error_label = QLabel("")
        self.error_label.setObjectName("ErrorLabel")
        self.error_label.setWordWrap(True)
        self.error_label.setVisible(False)
        card_layout.addWidget(self.error_label)

        self.next_btn = QPushButton("Przetlumacz kolejny plik")
        self.next_btn.setObjectName("SecondaryButton")
        self.next_btn.setCursor(Qt.PointingHandCursor)
        self.next_btn.setVisible(False)
        self.next_btn.clicked.connect(self._reset)
        card_layout.addWidget(self.next_btn)

        outer.addWidget(self.card)
        outer.addStretch(1)

    def set_mode(self, mode: TranslationMode):
        self.mode = mode
        titles = {
            TranslationMode.TEXT: "Tlumaczenie PDF (tekst)",
            TranslationMode.OCR_AND_TRANSLATE: "Tlumaczenie PDF (OCR – skan)",
            TranslationMode.OCR_ONLY: "Tylko OCR (bez tlumaczenia)",
        }
        self.title_label.setText(titles.get(mode, "Tlumaczenie"))
        self._reset(keep_mode=True)

    def _on_back(self):
        if self.worker and self.worker.isRunning():
            QMessageBox.warning(self, "Tlumaczenie w toku", "Najpierw przerwij lub zaczekaj na zakonczenie tlumaczenia.")
            return
        self.back_to_menu.emit()

    def _choose_pdf(self):
        path_str, _ = QFileDialog.getOpenFileName(self, "Wybierz plik PDF", "", "Pliki PDF (*.pdf)")
        if not path_str:
            return
        self.selected_pdf = Path(path_str)
        self.file_label.setText(f"Wybrany plik:\n{self.selected_pdf.name}")
        self.start_btn.setEnabled(True)

    def _start_translation(self):
        if not self.selected_pdf or not self.mode:
            return

        default_name = self.selected_pdf.stem + "_przetlumaczony.pdf"
        out_str, _ = QFileDialog.getSaveFileName(
            self, "Zapisz przetlumaczony PDF jako…", default_name, "Pliki PDF (*.pdf)"
        )
        if not out_str:
            return
        output_pdf = Path(out_str)

        self.choose_btn.setEnabled(False)
        self.start_btn.setVisible(False)
        self.error_label.setVisible(False)
        self.next_btn.setVisible(False)
        self.progress_bar.setVisible(True)
        self.progress_label.setVisible(True)
        self.cancel_btn.setVisible(True)
        self.progress_bar.setValue(0)
        self.progress_label.setText("Przygotowywanie…")

        self.worker = TranslationWorker(
            input_pdf=self.selected_pdf,
            output_pdf=output_pdf,
            mode=self.mode,
            translator=self.translator,
        )
        self.worker.progress.connect(self._on_progress)
        self.worker.finished_ok.connect(self._on_finished_ok)
        self.worker.finished_error.connect(self._on_finished_error)
        self.worker.start()

    def _cancel_translation(self):
        if self.worker:
            self.worker.request_cancel()
            self.progress_label.setText("Przerywanie…")

    @Slot(float, int, int)
    def _on_progress(self, fraction: float, page_index: int, total_pages: int):
        self.progress_bar.setValue(int(fraction * 100))
        self.progress_label.setText(f"Strona {page_index} z {total_pages}")

    @Slot(str)
    def _on_finished_ok(self, output_path: str):
        self.progress_bar.setVisible(False)
        self.progress_label.setVisible(False)
        self.cancel_btn.setVisible(False)
        self.choose_btn.setEnabled(True)
        self.next_btn.setVisible(True)
        self.file_label.setText(f"Gotowe! Zapisano:\n{output_path}")
        open_file_with_default_app(Path(output_path))

    @Slot(str)
    def _on_finished_error(self, message: str):
        self.progress_bar.setVisible(False)
        self.progress_label.setVisible(False)
        self.cancel_btn.setVisible(False)
        self.choose_btn.setEnabled(True)
        self.start_btn.setVisible(True)
        self.next_btn.setVisible(True)
        if message != "__CANCELLED__":
            self.error_label.setText(f"Błąd: {message}")
            self.error_label.setVisible(True)

    def _reset(self, keep_mode: bool = False):
        self.selected_pdf = None
        self.file_label.setText("Brak wybranego pliku")
        self.start_btn.setEnabled(False)
        self.start_btn.setVisible(True)
        self.choose_btn.setEnabled(True)
        self.progress_bar.setVisible(False)
        self.progress_label.setVisible(False)
        self.cancel_btn.setVisible(False)
        self.error_label.setVisible(False)
        self.next_btn.setVisible(False)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("PDF Translator")
        self.resize(640, 640)

        ocr_engine.configure_tesseract()

        model_path = default_model_path()
        self.translator = LocalTranslator(EngineConfig(model_path=model_path))

        self.stack = QStackedWidget()
        self.setCentralWidget(self.stack)

        self.menu_page = MainMenuPage()
        self.translation_page = TranslationPage(self.translator)

        self.stack.addWidget(self.menu_page)
        self.stack.addWidget(self.translation_page)

        self.menu_page.mode_chosen.connect(self._on_mode_chosen)
        self.translation_page.back_to_menu.connect(self._on_back_to_menu)

    def _on_mode_chosen(self, mode: TranslationMode):
        self.translation_page.set_mode(mode)
        self.stack.setCurrentWidget(self.translation_page)

    def _on_back_to_menu(self):
        self.stack.setCurrentWidget(self.menu_page)


def run_app():
    app = QApplication(sys.argv)
    app.setStyleSheet(DARK_PURPLE_BLUE_QSS)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
