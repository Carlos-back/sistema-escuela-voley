; Instalador de Flamingo Sys (Inno Setup 6)
;
; 1. Generar el ejecutable:  .venv\Scripts\python.exe -m PyInstaller FlamingoSys.spec --noconfirm
; 2. Compilar el instalador: ISCC.exe instalador\FlamingoSys.iss
;    Resultado: dist\instalador\FlamingoSys-Setup-<versión>.exe
;
; Conexión a la nube: si existe instalador\cliente.env (no se sube a git), se
; instala como %LOCALAPPDATA%\FlamingoSys\.env sin pisar uno existente. El .env
; del proyecto nunca entra al instalador.
; Al desinstalar se borra el programa, pero NO la base de datos del usuario
; (%LOCALAPPDATA%\FlamingoSys\data).

#define AppName "Flamingo Sys"
#define AppVersion "1.0.0"
#define AppExe "FlamingoSys.exe"

[Setup]
AppId={{6F2B8E64-3C1A-4E7B-9D51-FA1A5C0E7B21}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher=Flamingo Sys
DefaultDirName={autopf}\FlamingoSys
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
; Se instala para el usuario actual sin pedir permisos de administrador;
; quien quiera instalarlo para todos los usuarios puede elegirlo.
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
OutputDir=..\dist\instalador
OutputBaseFilename=FlamingoSys-Setup-{#AppVersion}
SetupIconFile=..\src\assets\images\flamingo.ico
UninstallDisplayIcon={app}\{#AppExe}
UninstallDisplayName={#AppName}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
CloseApplications=yes

[Languages]
Name: "es"; MessagesFile: "compiler:Languages\Spanish.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "..\dist\FlamingoSys\*"; DestDir: "{app}"; Excludes: ".env"; \
    Flags: ignoreversion recursesubdirs createallsubdirs
#ifexist "cliente.env"
Source: "cliente.env"; DestDir: "{localappdata}\FlamingoSys"; DestName: ".env"; \
    Flags: onlyifdoesntexist uninsneveruninstall
#endif

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\{#AppExe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExe}"; Description: "{cm:LaunchProgram,{#AppName}}"; \
    Flags: nowait postinstall skipifsilent
