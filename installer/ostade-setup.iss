; Ostade Windows NSIS/Inno Setup installer entry.
#define MyAppName "Ostade"
#define MyAppVersion "1.1.0"
#define MyAppPublisher "Ostade"
#define MyAppURL "https://github.com/toai1/ostade"
#define MyAppExeName "Ostade.exe"

[Setup]
AppId={{6E2A7C74-8D9A-4F2B-9A6E-2D9A6A3B8F11}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
DefaultDirName={autopf}\Ostade
DefaultGroupName=Ostade
AllowNoIcons=no
LicenseFile=LICENSE.txt
OutputDir=Output
OutputBaseFilename=Ostade-Setup-{#MyAppVersion}-Windows-x64
SetupIconFile=icon.ico
UninstallDisplayIcon={app}\Ostade.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=admin
DisableDirPage=no
DisableProgramGroupPage=no
CloseApplications=yes
CloseApplicationsFilter=Ostade.exe

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "arabic"; MessagesFile: "compiler:Languages\Arabic.isl"
Name: "french"; MessagesFile: "compiler:Languages\French.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; Flags: checkedonce

[Files]
Source: "..\build\electron-dist\win-unpacked\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs
Source: "icon.ico"; DestDir: "{app}"; Flags: ignoreversion
Source: "LICENSE.txt"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\Ostade"; Filename: "{app}\Ostade.exe"; WorkingDir: "{app}"
Name: "{autodesktop}\Ostade"; Filename: "{app}\Ostade.exe"; WorkingDir: "{app}"; Tasks: desktopicon
Name: "{group}\Uninstall Ostade"; Filename: "{uninstallexe}"

[Run]
Filename: "{app}\Ostade.exe"; Description: "Launch Ostade"; Flags: nowait postinstall skipifsilent
