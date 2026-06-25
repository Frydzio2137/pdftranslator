# Folder `tesseract/`

W wersji Windows tutaj powinna trafic **cala** zawartosc folderu
`C:\Program Files\Tesseract-OCR\` (czyli plik `tesseract.exe` oraz
podfolder `tessdata` z plikami jezykowymi, m.in. `pol.traineddata`
i `eng.traineddata`).

- Jesli budujesz przez **GitHub Actions** (zobacz glowny README.md,
  Krok 2, Opcja A) — ten folder wypelnia sie **automatycznie**, nic
  nie musisz robic recznie.
- Jesli budujesz **recznie na Windows** (Opcja B w README.md) —
  skopiuj tu zawartosc folderu z instalacji Tesseract.
- Na macOS podczas developmentu **nie musisz tu niczego wkladac** —
  program sam skorzysta z systemowego Tesseract zainstalowanego przez
  `brew install tesseract tesseract-lang`.
