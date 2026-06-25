; installer.iss
; --------------
; Skrypt Inno Setup. Pakuje zbudowany folder dist\PDF-Translator\ w JEDEN
; plik "PDF-Translator-Setup.exe", ktory dziadek po prostu klika 2x i
; instaluje program tak, jak kazdy inny program na Windows (Dalej, Dalej,
; Zainstaluj, Zakoncz).
;
; Wymaga: Inno Setup (https://jrsoftware.org/isinfo.php) - darmowy.
; Budowanie:  ISCC.exe installer.iss
; (albo: prawy przycisk na ten plik w Inno Setup Compiler -> Compile)

#define MyAppName "PDF Translator"
#define MyAppVersion "1.0"
#define MyAppPublisher "Filip Frydrychowski"
#define MyAppExeName "PDF-Translator.exe"

[Setup]
AppId={{8F2B6C9E-PDFT-RANS-0001-000000000001}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
OutputDir=installer_output
OutputBaseFilename=PDF-Translator-Setup
Compression=lzma2
SolidCompression=yes
ArchitecturesAllowed=x64
ArchitecturesInstallIn64BitMode=x64
; Polski jezyk instalatora - najwazniejsze dla dziadka
WizardStyle=modern

[Languages]
Name: "polish"; MessagesFile: "compiler:Languages\Polish.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Files]
; Kopiuje CALY zbudowany folder (program + model AI + Tesseract) do instalatora.
Source: "dist\PDF-Translator\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Utworz ikone na pulpicie"; GroupDescription: "Dodatkowe ikony:"

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Uruchom {#MyAppName}"; Flags: nowait postinstall skipifsilent
