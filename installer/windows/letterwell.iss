; Inno Setup script for the unsigned Windows installer:
;   dist\Letterwell-<version>-Windows.exe
;
; Build (Inno Setup 6.3 or later), from the repository root:
;   python -I tools/dist.py stage build/companions
;   iscc /DAppVersion=1.200 installer\windows\letterwell.iss
;
; StageDir defaults to build\dist\Letterwell-<AppVersion>, the folder that
; tools/dist.py writes. The release workflow builds this on windows-latest.
;
; The installer installs the static Letterwell TTFs and the companion fonts for
; all users into the Windows Fonts folder and registers each one under
; HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Fonts. It does not install
; the variable fonts, because the same family installed twice shows each style
; twice. The uninstaller removes the fonts and their registry entries.
;
; Silent install:    Letterwell-<version>-Windows.exe /VERYSILENT /SUPPRESSMSGBOXES /NORESTART /SP-
; Silent uninstall:  "%ProgramFiles%\Letterwell Fonts\unins000.exe" /VERYSILENT /SUPPRESSMSGBOXES /NORESTART

#ifndef AppVersion
  #error Pass the version: iscc /DAppVersion=1.200 installer\windows\letterwell.iss
#endif
#ifndef StageDir
  #define StageDir "..\..\build\dist\Letterwell-" + AppVersion
#endif
#ifndef LicenseText
  #define LicenseText "..\..\build\dist\license-windows.txt"
#endif
#ifndef OutputDir
  #define OutputDir "..\..\dist"
#endif

[Setup]
; Keep AppId the same in every release, so a new version upgrades the old one.
AppId={{ECC2B899-6206-41B5-AFD4-0C4BA447CFB6}
AppName=Letterwell Fonts
AppVersion={#AppVersion}
AppVerName=Letterwell Fonts {#AppVersion}
AppPublisher=The Letterwell Project Authors
AppPublisherURL=https://github.com/markpaik/letterwell-fonts
AppSupportURL=https://github.com/markpaik/letterwell-fonts
AppUpdatesURL=https://github.com/markpaik/letterwell-fonts/releases/latest
AppCopyright=Copyright 2026 The Letterwell Project Authors
VersionInfoVersion={#AppVersion}
VersionInfoDescription=Letterwell Fonts installer
DefaultDirName={autopf}\Letterwell Fonts
DisableDirPage=yes
DisableProgramGroupPage=yes
DisableReadyPage=no
PrivilegesRequired=admin
ArchitecturesInstallIn64BitMode=x64compatible
LicenseFile={#LicenseText}
OutputDir={#OutputDir}
OutputBaseFilename=Letterwell-{#AppVersion}-Windows
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
UninstallDisplayName=Letterwell Fonts {#AppVersion}

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Messages]
WelcomeLabel2=This installs the Letterwell fonts for every user on this computer.%n%nIt also installs three companion fonts for Chinese, Japanese, and Arabic: LXGW WenKai GB Medium, Klee One SemiBold, and Noto Naskh Arabic. They are the unchanged files from their makers.%n%nClose Word, PowerPoint, and other open apps before you continue.
FinishedLabel=The Letterwell fonts are installed. Open Word, PowerPoint, or any other app, and the Letterwell families are in the font menu.

; FontInstall is the font's full name (name ID 4). Inno Setup adds " (TrueType)"
; and writes it to the registry with the file name. The files are unchanged.
; restartreplace: if an app holds a font file open during an upgrade, Windows
; replaces the file at the next restart.
[Files]
Source: "{#StageDir}\static\LetterwellInfant-Regular.ttf";            DestDir: "{autofonts}"; FontInstall: "Letterwell Infant Regular";              Flags: ignoreversion restartreplace
Source: "{#StageDir}\static\LetterwellInfant-Bold.ttf";               DestDir: "{autofonts}"; FontInstall: "Letterwell Infant Bold";                 Flags: ignoreversion restartreplace
Source: "{#StageDir}\static\LetterwellPrimary-Regular.ttf";           DestDir: "{autofonts}"; FontInstall: "Letterwell Primary Regular";             Flags: ignoreversion restartreplace
Source: "{#StageDir}\static\LetterwellPrimary-Bold.ttf";              DestDir: "{autofonts}"; FontInstall: "Letterwell Primary Bold";                Flags: ignoreversion restartreplace
Source: "{#StageDir}\static\LetterwellPrimaryBook-Regular.ttf";       DestDir: "{autofonts}"; FontInstall: "Letterwell Primary Book Regular";        Flags: ignoreversion restartreplace
Source: "{#StageDir}\static\LetterwellPrimaryBook-Bold.ttf";          DestDir: "{autofonts}"; FontInstall: "Letterwell Primary Book Bold";           Flags: ignoreversion restartreplace
Source: "{#StageDir}\static\LetterwellReader-Regular.ttf";            DestDir: "{autofonts}"; FontInstall: "Letterwell Reader Regular";              Flags: ignoreversion restartreplace
Source: "{#StageDir}\static\LetterwellReader-Bold.ttf";               DestDir: "{autofonts}"; FontInstall: "Letterwell Reader Bold";                 Flags: ignoreversion restartreplace
Source: "{#StageDir}\static\LetterwellInfantSpaced-Regular.ttf";      DestDir: "{autofonts}"; FontInstall: "Letterwell Infant Spaced Regular";       Flags: ignoreversion restartreplace
Source: "{#StageDir}\static\LetterwellInfantSpaced-Bold.ttf";         DestDir: "{autofonts}"; FontInstall: "Letterwell Infant Spaced Bold";          Flags: ignoreversion restartreplace
Source: "{#StageDir}\static\LetterwellPrimarySpaced-Regular.ttf";     DestDir: "{autofonts}"; FontInstall: "Letterwell Primary Spaced Regular";      Flags: ignoreversion restartreplace
Source: "{#StageDir}\static\LetterwellPrimarySpaced-Bold.ttf";        DestDir: "{autofonts}"; FontInstall: "Letterwell Primary Spaced Bold";         Flags: ignoreversion restartreplace
Source: "{#StageDir}\static\LetterwellPrimaryBookSpaced-Regular.ttf"; DestDir: "{autofonts}"; FontInstall: "Letterwell Primary Book Spaced Regular"; Flags: ignoreversion restartreplace
Source: "{#StageDir}\static\LetterwellPrimaryBookSpaced-Bold.ttf";    DestDir: "{autofonts}"; FontInstall: "Letterwell Primary Book Spaced Bold";    Flags: ignoreversion restartreplace
Source: "{#StageDir}\static\LetterwellReaderSpaced-Regular.ttf";      DestDir: "{autofonts}"; FontInstall: "Letterwell Reader Spaced Regular";       Flags: ignoreversion restartreplace
Source: "{#StageDir}\static\LetterwellReaderSpaced-Bold.ttf";         DestDir: "{autofonts}"; FontInstall: "Letterwell Reader Spaced Bold";          Flags: ignoreversion restartreplace
Source: "{#StageDir}\companions\LXGW WenKai GB\LXGWWenKaiGB-Medium.ttf";        DestDir: "{autofonts}"; FontInstall: "LXGW WenKai GB Medium";     Flags: ignoreversion restartreplace
Source: "{#StageDir}\companions\Klee One\KleeOne-SemiBold.ttf";                 DestDir: "{autofonts}"; FontInstall: "Klee One SemiBold";         Flags: ignoreversion restartreplace
Source: "{#StageDir}\companions\Noto Naskh Arabic\NotoNaskhArabic-Regular.ttf"; DestDir: "{autofonts}"; FontInstall: "Noto Naskh Arabic Regular"; Flags: ignoreversion restartreplace
Source: "{#StageDir}\companions\Noto Naskh Arabic\NotoNaskhArabic-Bold.ttf";    DestDir: "{autofonts}"; FontInstall: "Noto Naskh Arabic Bold";    Flags: ignoreversion restartreplace

; The license files, next to the uninstaller.
Source: "{#StageDir}\OFL.txt";                               DestDir: "{app}\licenses"; DestName: "Letterwell-OFL.txt";        Flags: ignoreversion
Source: "{#StageDir}\companions\LXGW WenKai GB\OFL.txt";     DestDir: "{app}\licenses"; DestName: "LXGWWenKaiGB-OFL.txt";      Flags: ignoreversion
Source: "{#StageDir}\companions\Klee One\OFL.txt";           DestDir: "{app}\licenses"; DestName: "KleeOne-OFL.txt";           Flags: ignoreversion
Source: "{#StageDir}\companions\Noto Naskh Arabic\OFL.txt";  DestDir: "{app}\licenses"; DestName: "NotoNaskhArabic-OFL.txt";   Flags: ignoreversion
Source: "{#StageDir}\INSTALL.txt";                           DestDir: "{app}";          Flags: ignoreversion
