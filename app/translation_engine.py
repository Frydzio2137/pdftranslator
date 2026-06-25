"""
translation_engine.py
----------------------
Lokalny silnik tlumaczenia oparty o llama-cpp-python.
Dziala w 100% offline - model GGUF jest wczytywany z dysku
(plik .gguf umieszczony w folderze 'models' rozprowadzanym razem z aplikacja).

Zastepuje oryginalny mechanizm z wersji macOS, ktory wysylal zapytania
HTTP do LM Studio na http://127.0.0.1:1234. Tutaj model dziala w tym samym
procesie co aplikacja - nie trzeba uruchamiac zadnego dodatkowego programu.
"""

from __future__ import annotations

import re
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Optional


# Usuwa ewentualne blizny <think>...</think> ktore generuja tzw. "modele myslace"
# (np. warianty *-thinking). Niektore male modele GGUF tego nie generuja wcale,
# ale zostawiamy to jako zabezpieczenie.
_THINK_BLOCK_RE = re.compile(r"<think>.*?</think>", re.IGNORECASE | re.DOTALL)

# Linie ktore model czasem dorzuca jako "komentarz" - usuwamy je tak jak w oryginale.
_FORBIDDEN_PREFIXES = ("note:", "comment:", "thought:", "explanation:", "summary:")


def clean_llm_output(text: str) -> str:
    """Czysci wyjscie modelu z artefaktow (komentarze, bloki <think>, nawiasy)."""
    text = _THINK_BLOCK_RE.sub("", text)
    cleaned_lines = []
    for line in text.split("\n"):
        stripped = line.strip()
        lower = stripped.lower()
        if stripped.startswith("[") or stripped.startswith("("):
            continue
        if any(lower.startswith(p) or p in lower for p in _FORBIDDEN_PREFIXES):
            continue
        cleaned_lines.append(line)
    return "\n".join(cleaned_lines).strip()


class ModelNotFoundError(RuntimeError):
    pass


@dataclass
class EngineConfig:
    model_path: Path
    n_ctx: int = 4096
    n_threads: Optional[int] = None  # None = auto (llama.cpp wykryje liczbe rdzeni)
    n_gpu_layers: int = 0  # 0 = tylko CPU (dziadek nie musi miec karty graficznej)


class LocalTranslator:
    """
    Owija model llama.cpp i udostepnia prosta metode translate_chunk().
    Model jest wczytywany leniwie (lazy) przy pierwszym uzyciu, w tle,
    zeby okno aplikacji nie "zamarzlo" na starcie.
    """

    def __init__(self, config: EngineConfig):
        self.config = config
        self._llm = None
        self._lock = threading.Lock()

    def _ensure_loaded(self):
        if self._llm is not None:
            return
        with self._lock:
            if self._llm is not None:
                return
            if not self.config.model_path.exists():
                raise ModelNotFoundError(
                    f"Nie znaleziono pliku modelu: {self.config.model_path}\n"
                    "Sprawdz instrukcje w README.md - plik .gguf musi byc "
                    "umieszczony w folderze 'models'."
                )
            try:
                from llama_cpp import Llama
            except ImportError as e:
                raise RuntimeError(
                    "Brak biblioteki llama-cpp-python. Zainstaluj zaleznosci: "
                    "pip install -r requirements.txt"
                ) from e

            self._llm = Llama(
                model_path=str(self.config.model_path),
                n_ctx=self.config.n_ctx,
                n_threads=self.config.n_threads,
                n_gpu_layers=self.config.n_gpu_layers,
                verbose=False,
            )

    def is_ready(self) -> bool:
        return self._llm is not None

    def warmup(self):
        """Wczytuje model do pamieci z gory (mozna wywolac w tle przy starcie apki)."""
        self._ensure_loaded()

    def translate_chunk(self, text: str, target_language_name: str = "polski") -> str:
        """Tlumaczy pojedynczy fragment tekstu. Zwraca przetlumaczony tekst (oczyszczony)."""
        if not text.strip():
            return text

        self._ensure_loaded()

        system_prompt = (
            "Jestes profesjonalnym tlumaczem ksiazek i dokumentow. "
            f"Przetlumacz w pelni i wiernie podany tekst na jezyk: {target_language_name}. "
            "Nie streszczaj, nie pomijaj i nie skracaj zadnej czesci tekstu. "
            "Zachowaj sens, ton i podzial na akapity. "
            "Zwroc WYLACZNIE przetlumaczony tekst - bez wstepu, bez komentarzy, "
            "bez uwag w nawiasach, bez wlasnych dopiskow."
        )

        result = self._llm.create_chat_completion(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": text},
            ],
            temperature=0.0,
            max_tokens=1500,
            top_p=0.9,
            stop=["Note:", "Comment:", "Thought:", "Explanation:", "Summary:"],
        )
        content = result["choices"][0]["message"]["content"] or ""
        content = content.strip()
        if len(content) > 8000:
            content = content[:8000]
        cleaned = clean_llm_output(content)
        return cleaned if cleaned else text  # falowanie bezpieczne - nigdy nie zwroc pustego tekstu
