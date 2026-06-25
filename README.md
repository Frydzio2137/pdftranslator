# PDF Translator — wersja cross-platform (Windows + macOS)

To jest przepisana, cross-platformowa wersja Twojej oryginalnej aplikacji
macOS (Swift/SwiftUI). Dziala dokladnie na tej samej zasadzie:

1. Wybierasz plik PDF i tryb (tekst / OCR+tlumaczenie / tylko OCR).
2. Program wyciaga tekst (natywny albo przez OCR, jesli to skan).
3. Tekst tlumaczy **lokalny model AI** wbudowany w program (zero internetu,
   zero oplat, zero konfiguracji przez uzytkownika koncowego).
4. Zapisuje nowy, przetlumaczony PDF i otwiera go automatycznie.

## Co zmienilo sie wzgledem wersji macOS

| Element oryginalu (Swift/macOS)        | Zamiennik w tej wersji (Python, Windows+macOS) |
|-----------------------------------------|--------------------------------------------------|
| SwiftUI (interfejs)                     | PySide6 (Qt) — ten sam ciemny, fioletowy motyw  |
| PDFKit (odczyt/zapis PDF)               | PyMuPDF (`fitz`)                                |
| Vision (OCR, tylko macOS)               | Tesseract OCR (dziala na Win i Mac identycznie) |
| LM Studio (zewnetrzny serwer HTTP)      | llama-cpp-python — model AI wbudowany w program |
| AppKit (NSFont, NSSavePanel, itd.)      | Qt (wieloplatformowe okna i dialogi)            |

Logika dzielenia tekstu na fragmenty (~600 znakow), czyszczenia odpowiedzi
modelu z komentarzy oraz automatycznego "przelewania" tlumaczenia na kolejne
strony PDF — zostala zachowana tak, jak w oryginale.

## Struktura projektu

```
pdf-translator-win/
├── main.py                      <- punkt startowy (do testow: python main.py)
├── app/
│   ├── main_window.py           <- interfejs (PySide6)
│   ├── translation_engine.py    <- lokalny model AI (llama-cpp-python)
│   ├── translation_job.py       <- laczy ekstrakcje + OCR + tlumaczenie
│   ├── pdf_processor.py         <- PyMuPDF: czytanie/pisanie PDF
│   ├── ocr_engine.py            <- Tesseract OCR
│   └── styles.py                <- wyglad (ciemny, fioletowo-niebieski)
├── models/                      <- TU WSTAW plik modelu .gguf (zobacz models/README.md)
├── tesseract/                   <- TU TRAFIA przenosna instalacja Tesseract (Windows)
├── requirements.txt
├── pdf_translator.spec          <- konfiguracja PyInstaller (budowanie .exe)
├── installer.iss                <- konfiguracja Inno Setup (budowanie Setup.exe)
└── .github/workflows/build-windows.yml  <- automatyczne budowanie w chmurze GitHub
```

## Krok 1: testowanie na Twoim Macu (zanim zbudujesz wersje dla dziadka)

```bash
cd pdf-translator-win
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Na macOS Tesseract instalujesz przez Homebrew (jednorazowo, do testow):
brew install tesseract tesseract-lang

# Wloz plik modelu .gguf do folderu models/ (zobacz models/README.md)

python main.py
```

Jesli wszystko dziala lokalnie na Macu (z systemowym Tesseractem) — logika
programu jest dobra. Pozostaje "tylko" zbudowac wersje instalacyjna dla
Windows, w ktorej Tesseract i model AI sa juz **dolaczone do programu**
(dziadek niczego nie instaluje recznie).

## Krok 2: zbudowanie instalatora dla Windows

Masz dwie opcje. **Opcja A jest prostsza, bo nie potrzebujesz komputera
z Windows.**

### Opcja A (polecana): GitHub Actions — budowanie w chmurze

Ty pracujesz na Macu, ale GitHub może za Ciebie zbudować program na
maszynie z Windows w chmurze i dac Ci gotowy plik `.exe`.

1. Wgraj ten folder jako repozytorium na GitHub (moze byc prywatne).
2. W zakladce **Actions** odpal workflow "Build Windows Installer"
   (przycisk "Run workflow") — albo zrob `git push`, uruchomi sie sam.
3. Workflow automatycznie:
   - pobierze model AI (.gguf) z Hugging Face,
   - zainstaluje i dolaczy Tesseract OCR (z jezykiem polskim),
   - zbuduje program przez PyInstaller,
   - spakuje wszystko w jeden plik `PDF-Translator-Setup.exe` przez Inno Setup.
4. Po zakonczeniu (15-30 minut, najdluzej trwa sciaganie modelu AI),
   wejdz w ten przebieg workflow -> sekcja **Artifacts** -> pobierz
   `PDF-Translator-Setup`.
5. To jest finalny plik instalacyjny — wyslij go dziadkowi
   (np. przez WeTransfer/Dysk Google, bo plik bedzie miec kilka GB).

**WAZNE:** zanim odpalisz workflow, otworz plik
`.github/workflows/build-windows.yml` i sprawdz/zaktualizuj zmienna
`MODEL_URL` — sprawdz na https://huggingface.co, czy podany tam adres
pliku modelu wciaz istnieje (nazwy plikow czasem sie zmieniaja).

### Opcja B: budowanie recznie na komputerze z Windows

Jesli masz dostep do jakiegokolwiek komputera z Windows (np. pozyczonego):

1. Zainstaluj Python 3.11 (https://python.org) — przy instalacji zaznacz
   "Add Python to PATH".
2. Zainstaluj Tesseract OCR dla Windows:
   https://github.com/UB-Mannheim/tesseract/wiki — podczas instalacji
   zaznacz jezyk polski. Po instalacji skopiuj caly folder
   `C:\Program Files\Tesseract-OCR\` do `tesseract\` w projekcie.
3. Zainstaluj Inno Setup: https://jrsoftware.org/isdl.php
4. Wloz plik modelu `.gguf` do folderu `models\`.
5. W terminalu (PowerShell), w folderze projektu:
   ```powershell
   pip install -r requirements.txt
   pyinstaller pdf_translator.spec
   & "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" installer.iss
   ```
6. Gotowy plik znajdziesz w `installer_output\PDF-Translator-Setup.exe`.

## Krok 3: instalacja u dziadka

Dziadek po prostu:
1. Otwiera przeslany plik `PDF-Translator-Setup.exe`.
2. Klika "Dalej", "Dalej", "Zainstaluj", "Zakoncz" (instalator jest po polsku).
3. Na pulpicie pojawia sie ikona "PDF Translator" — klika i uzywa programu,
   tak jak kazdego innego programu na Windows. Nic wiecej nie trzeba
   konfigurowac — model AI i OCR sa juz w programie.

## Czego sie spodziewac (wazne do ustawienia oczekiwan)

- **Predkosc:** lokalny model AI na zwyklym laptopie (bez karty graficznej)
  tlumaczy tekst wolniej niz np. ChatGPT w internecie. Strona ksiazki to
  raczej kilka-kilkanascie sekund, a cala ksiazka — od kilku minut do
  kilkudziesieciu minut, w zaleznosci od dlugosci i mocy komputera.
  Program dziala w tle (progress bar), wiec mozna w tym czasie robic
  cokolwiek innego na komputerze.
- **Jakosc tlumaczenia:** model 3B/7B Qwen2.5 (wbudowany) tlumaczy bardzo
  dobrze proste i srednio skomplikowane teksty. Nie bedzie idealny jak
  najlepsze platne API (GPT-4, DeepL Pro), ale jest "inteligentny" — rozumie
  kontekst, nie tlumaczy slowo-w-slowo.
- **Rozmiar instalatora:** kilka GB (model AI + Tesseract). To jednorazowe
  pobranie, potem program dziala juz lokalnie bez internetu.

## Mozliwe problemy

- **"Nie znaleziono pliku modelu"** — sprawdz, czy w folderze `models/`
  (a w wersji zbudowanej: w folderze programu) jest plik `.gguf`.
- **OCR nie rozpoznaje polskich znakow** — sprawdz, czy w folderze
  `tesseract/tessdata/` jest plik `pol.traineddata`.
- **Program dziala bardzo wolno** — sprob mniejszego modelu
  (np. Qwen2.5-1.5B-Instruct-GGUF, zobacz `models/README.md`).
- **llama-cpp-python nie chce sie zainstalowac przez pip** — zwykle
  oznacza to, ze pip probuje kompilowac ze zrodel. Sprobuj:
  `pip install llama-cpp-python --prefer-binary` albo zainstaluj
  najnowszy pip (`pip install --upgrade pip`) przed instalacja zaleznosci.
