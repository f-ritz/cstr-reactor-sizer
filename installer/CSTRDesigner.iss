#define MyAppName "CSTR Designer"
#define MyAppVersion "1.1.0"
#define MyAppExeName "CSTRDesigner.exe"

[Setup]
AppId={{7CA8812A-CB0E-4D1B-98C1-8DD01B297E65}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher=Fritz Wolfram
VersionInfoCompany=Fritz Wolfram
VersionInfoVersion=1.1.0.0
VersionInfoProductName=CSTR Designer
VersionInfoProductVersion=1.1.0
AppPublisherURL=https://github.com/f-ritz/cstr-reactor-sizer
AppSupportURL=https://github.com/f-ritz/cstr-reactor-sizer/issues
DefaultDirName={localappdata}\Programs\CSTR Designer
DefaultGroupName=CSTR Designer
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=output
OutputBaseFilename=CSTR-Designer-Setup-x64
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
SetupIconFile=..\build-assets\cstr.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
LicenseFile=..\LICENSE

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional shortcuts:"; Flags: unchecked

[Files]
Source: "..\dist\CSTRDesigner\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\README.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\BENCHMARKS.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\LICENSE"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\CSTR Designer"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\CSTR Designer"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch CSTR Designer"; Flags: nowait postinstall skipifsilent
