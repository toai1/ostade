; ============================================================================
;  Ostade - Windows installer
;  Inno Setup 6 script (plain wizard: Next -> Next -> Next -> Finish)
;
;  Before compiling, build the desktop app:
;      cd electron
;      npx electron-builder --win --x64
;
;  Then compile:
;      "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" convertx_setup.iss
;
;  Output: installer\Output\Ostade-Setup-1.1.0.exe
; ============================================================================

#define MyAppName      "Ostade"
#define MyAppVersion   "1.1.0"
#define MyAppPublisher "Ostade"
#define MyAppURL       "https://ostade.app"
#define MyAppExeName   "Ostade.exe"

; Folder produced by electron-builder (win.target = "dir").
#define MyAppSource    "build\electron-dist\win-unpacked"

; ---------------------------------------------------------------------------
; Stop with a readable message instead of a cryptic "no files found" error.
; ---------------------------------------------------------------------------
#if !DirExists(AddBackslash(SourcePath) + MyAppSource)
  #error "Packaged app not found in 'build\electron-dist\win-unpacked'. Run 'cd electron' then 'npx electron-builder --win --x64' before compiling this installer."
#endif

[Setup]
AppId={{8F3C2A71-5D9B-4E6A-B2C8-7A1F4D9E3B56}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}/support
AppUpdatesURL={#MyAppURL}
AppComments=The private network for lawyers
VersionInfoVersion=1.1.0.0
VersionInfoCompany={#MyAppPublisher}
VersionInfoDescription={#MyAppName} Setup
VersionInfoProductName={#MyAppName}
VersionInfoProductVersion={#MyAppVersion}

; Per-user install: no UAC prompt, and the bundled backend can write its
; database/uploads next to itself inside the install folder.
PrivilegesRequired=lowest
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
AllowNoIcons=yes

; Wizard pages: Welcome -> Destination -> Tasks -> Ready -> Installing -> Finish
DisableWelcomePage=no
WizardStyle=modern
ShowLanguageDialog=no

OutputDir=installer\Output
OutputBaseFilename=Ostade-Setup-{#MyAppVersion}
SetupIconFile=electron\icon.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
UninstallDisplayName={#MyAppName}

Compression=lzma2/max
SolidCompression=yes
; The model-inclusive build is larger than 2,100,000,000 bytes, which both
; requires disk spanning and conveniently keeps every output file below
; GitHub's 2 GiB per-asset release limit. Users put all Ostade-Setup-*.bin
; files in the same folder as the .exe and run it; Inno finds the slices.
DiskSpanning=yes
SlicesPerDisk=1
; Keep each slice below GitHub's 2 GiB per-asset release limit. Inno Setup
; 6.5+ can split a large file (the 2.5 GB model) across slices.
DiskSliceSize=1800000000
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0

CloseApplications=yes
RestartApplications=no

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "arabic"; MessagesFile: "compiler:Languages\Arabic.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: checkedonce

[Files]
; Whole electron-builder output: Ostade.exe, DLLs, resources\, locales\ ...
; The 2.5 GB model file is excluded here and copied below without
; compression (GGUF weights are incompressible and would slow the
; installer down for many minutes).
Source: "{#MyAppSource}\*"; DestDir: "{app}"; Excludes: "resources\llm-model\models\*.gguf"; Flags: ignoreversion recursesubdirs createallsubdirs

; The local AI model (Qwen3 via llama.cpp) - stored, not compressed.
#if DirExists(AddBackslash(SourcePath) + MyAppSource + "\resources\llm-model\models")
Source: "{#MyAppSource}\resources\llm-model\models\*"; DestDir: "{app}\resources\llm-model\models"; Flags: ignoreversion nocompression
  #if !DirExists(AddBackslash(SourcePath) + MyAppSource + "\resources\llm")
Source: "llm-runtime-dist\*"; DestDir: "{app}\resources\llm"; Flags: ignoreversion recursesubdirs createallsubdirs
  #endif
#else
  #if DirExists(AddBackslash(SourcePath) + "llm-model-dist")
Source: "llm-model-dist\models\*"; DestDir: "{app}\resources\llm-model\models"; Flags: ignoreversion nocompression
  #endif
  #if DirExists(AddBackslash(SourcePath) + "llm-runtime-dist")
Source: "llm-runtime-dist\*"; DestDir: "{app}\resources\llm"; Flags: ignoreversion recursesubdirs createallsubdirs
  #endif
#endif

; Fallbacks for a source-style build where the backend/frontend were not
; copied into resources\ by electron-builder. Skipped when they are already there.
#if !DirExists(AddBackslash(SourcePath) + MyAppSource + "\resources\backend")
  #if DirExists(AddBackslash(SourcePath) + "backend-dist")
Source: "backend-dist\*"; DestDir: "{app}\resources\backend"; Flags: ignoreversion recursesubdirs createallsubdirs
  #endif
#endif
#if !DirExists(AddBackslash(SourcePath) + MyAppSource + "\resources\frontend")
  #if DirExists(AddBackslash(SourcePath) + "frontend-out")
Source: "frontend-out\*"; DestDir: "{app}\resources\frontend"; Flags: ignoreversion recursesubdirs createallsubdirs
  #endif
#endif

[InstallDelete]
; Clear Chromium's HTTP cache on install/upgrade, otherwise an old frontend
; (from a previous build) can keep being shown from the cache.
Type: filesandordirs; Name: "{userappdata}\Ostade\Cache"
Type: filesandordirs; Name: "{userappdata}\Ostade\Code Cache"
Type: filesandordirs; Name: "{userappdata}\Ostade\GPUCache"
Type: filesandordirs; Name: "{userappdata}\Ostade\DawnCache"
Type: filesandordirs; Name: "{userappdata}\Ostade\Shared Dictionary"
Type: filesandordirs; Name: "{userappdata}\Ostade\Service Worker"
; Legacy Chromium profile folders from the pre-rename build.
Type: filesandordirs; Name: "{userappdata}\mizan-desktop\Cache"
Type: filesandordirs; Name: "{userappdata}\mizan-desktop\Code Cache"
Type: filesandordirs; Name: "{userappdata}\mizan-desktop\GPUCache"
Type: filesandordirs; Name: "{userappdata}\mizan-desktop\DawnCache"
Type: filesandordirs; Name: "{userappdata}\mizan-desktop\Shared Dictionary"
Type: filesandordirs; Name: "{userappdata}\mizan-desktop\Service Worker"

[Dirs]
; The backend keeps its data next to its own executable.
Name: "{app}\resources\backend\data\uploads"
Name: "{app}\resources\backend\data\processed"

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"; AppUserModelID: "com.ostade.app"
Name: "{group}\{cm:UninstallProgram,{#MyAppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"; Tasks: desktopicon; AppUserModelID: "com.ostade.app"

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent

[UninstallRun]
; Make sure the app and its backend server are not running while uninstalling.
Filename: "{sys}\taskkill.exe"; Parameters: "/F /IM ""{#MyAppExeName}"""; Flags: runhidden; RunOnceId: "KillApp"
Filename: "{sys}\taskkill.exe"; Parameters: "/F /IM ""ostade-server.exe"""; Flags: runhidden; RunOnceId: "KillServer"
Filename: "{sys}\taskkill.exe"; Parameters: "/F /IM ""convertx-server.exe"""; Flags: runhidden; RunOnceId: "KillLegacyServer"
Filename: "{sys}\taskkill.exe"; Parameters: "/F /IM ""llama-server.exe"""; Flags: runhidden; RunOnceId: "KillLlm"

[UninstallDelete]
; Chromium writes debug.log next to the exe at runtime.
Type: files; Name: "{app}\debug.log"
Type: dirifempty; Name: "{app}"
