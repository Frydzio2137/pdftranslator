# Folder `models/`

Tutaj musi sie znalezc **jeden plik `.gguf`** - to jest "mozg" tlumacza
(lokalny model AI, dziala w 100% offline, bez internetu).

Program automatycznie wczyta pierwszy znaleziony plik `*.gguf` w tym folderze.

## Skad wziac model?

Modele GGUF mozna pobrac (bezplatnie) z Hugging Face: https://huggingface.co

### Rekomendacja (dobry balans jakosc / rozmiar / szybkosc na zwyklym komputerze)

- **Qwen2.5-3B-Instruct-GGUF** (kwantyzacja `q4_k_m`) - ok. 2 GB
  Przykladowy adres (zweryfikuj na Hugging Face, czy nazwa pliku sie nie zmienila):
  `https://huggingface.co/Qwen/Qwen2.5-3B-Instruct-GGUF`

### Jesli komputer dziadka jest mocny (8+ GB RAM, nowszy procesor)

- **Qwen2.5-7B-Instruct-GGUF** (kwantyzacja `q4_k_m`) - ok. 4.5 GB
  Lepsza jakosc tlumaczenia ksiazek, ale wolniejsze dzialanie na slabszym sprzecie.

### Jesli wolisz mniejszy plik / starszy komputer

- **Qwen2.5-1.5B-Instruct-GGUF** (kwantyzacja `q4_k_m`) - ok. 1 GB
  Szybsze, ale jakosc tlumaczenia nieco slabsza przy skomplikowanych zdaniach.

## Jak pobrac plik?

1. Wejdz na strone modelu na Hugging Face (link wyzej).
2. Znajdz zakladke "Files and versions".
3. Pobierz plik z konczowka `-q4_k_m.gguf` (kliknij ikonke pobierania przy pliku).
4. Wloz pobrany plik `.gguf` do tego folderu (`models/`).

## Uwaga

Nie umieszczaj w tym folderze wiecej niz jednego pliku `.gguf` na raz -
program wezmie pierwszy, ktory znajdzie (alfabetycznie).
