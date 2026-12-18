; Instalador de YOW (Your Own Whisper) — compilar con Inno Setup 6:  powershell -File instalador\compilar.ps1

#define AppVer GetEnv("YOW_VERSION")
#if AppVer == ""
  #define AppVer "1.0.0"
#endif
#define AppUrl "https://github.com/JMRR45/yow"

[Setup]
AppId={{7C1E5B9A-3F42-4D8E-9B6A-0A7F2E4C9D11}
AppName=YOW
AppVersion={#AppVer}
AppVerName=YOW {#AppVer}
AppPublisher=JMRR45
AppPublisherURL={#AppUrl}
AppSupportURL={#AppUrl}/issues
AppUpdatesURL={#AppUrl}/releases
DefaultDirName={localappdata}\Programs\YOW
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=..\dist
OutputBaseFilename=YOW-Setup-{#AppVer}
SetupIconFile=..\assets\yow.ico
UninstallDisplayIcon={app}\assets\yow.ico
UninstallDisplayName=YOW - Your Own Whisper
WizardStyle=modern
Compression=lzma2
SolidCompression=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0

[Languages]
Name: "es"; MessagesFile: "compiler:Languages\Spanish.isl"
Name: "en"; MessagesFile: "compiler:Default.isl"

[CustomMessages]
es.Startup=Iniciar YOW con Windows
en.Startup=Start YOW with Windows
es.ImportWispr=Importar mi diccionario y snippets de Wispr Flow
en.ImportWispr=Import my Wispr Flow dictionary and snippets
es.Deps=Instalando Python, dependencias y el modelo de Whisper (se abre una ventana, puede tardar varios minutos)...
en.Deps=Installing Python, dependencies and the Whisper model (a window opens, this can take several minutes)...
es.DepsFailed=No se completo la instalacion de dependencias. Puedes reintentarlo desde el menu Inicio: "Reparar YOW".
en.DepsFailed=Dependency setup did not finish. You can retry from the Start menu: "Repair YOW".
es.DeleteData=¿Borrar tambien tu configuracion, diccionario, historial y modelos descargados (%LOCALAPPDATA%\YOW)?
en.DeleteData=Also delete your settings, dictionary, history and downloaded models (%LOCALAPPDATA%\YOW)?
es.Launch=Abrir YOW
en.Launch=Launch YOW
es.Repair=Reparar YOW
en.Repair=Repair YOW

[Tasks]
Name: "startup"; Description: "{cm:Startup}"
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked
Name: "importwispr"; Description: "{cm:ImportWispr}"; Check: WisprInstalado

[Files]
Source: "..\yow.py"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\rutas.py"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\importar_wispr.py"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\config.default.json"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\diccionario.ejemplo.json"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\requirements.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\README.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\assets\yow.ico"; DestDir: "{app}\assets"; Flags: ignoreversion
Source: "..\assets\yow.png"; DestDir: "{app}\assets"; Flags: ignoreversion
Source: "configurar.ps1"; DestDir: "{app}\instalador"; Flags: ignoreversion
Source: "detener.ps1"; DestDir: "{app}\instalador"; Flags: ignoreversion
Source: "detener.ps1"; Flags: dontcopy

[Icons]
Name: "{autoprograms}\YOW"; Filename: "{app}\.venv\Scripts\pythonw.exe"; Parameters: """{app}\yow.py"""; WorkingDir: "{app}"; IconFilename: "{app}\assets\yow.ico"; Comment: "Your Own Whisper - dictado por voz local"
Name: "{autoprograms}\{cm:Repair}"; Filename: "powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -File ""{app}\instalador\configurar.ps1"" -App ""{app}"""; WorkingDir: "{app}"; IconFilename: "{app}\assets\yow.ico"
Name: "{autodesktop}\YOW"; Filename: "{app}\.venv\Scripts\pythonw.exe"; Parameters: """{app}\yow.py"""; WorkingDir: "{app}"; IconFilename: "{app}\assets\yow.ico"; Tasks: desktopicon
Name: "{userstartup}\YOW"; Filename: "{app}\.venv\Scripts\pythonw.exe"; Parameters: """{app}\yow.py"""; WorkingDir: "{app}"; IconFilename: "{app}\assets\yow.ico"; Tasks: startup

[Run]
Filename: "{app}\.venv\Scripts\pythonw.exe"; Parameters: """{app}\yow.py"""; WorkingDir: "{app}"; Description: "{cm:Launch}"; Flags: postinstall nowait skipifsilent; Check: EntornoListo

[UninstallRun]
Filename: "powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -File ""{app}\instalador\detener.ps1"""; Flags: runhidden; RunOnceId: "DetenerYOW"

[UninstallDelete]
Type: filesandordirs; Name: "{app}\.venv"
Type: filesandordirs; Name: "{app}\__pycache__"

[Code]
function WisprInstalado: Boolean;
begin
  Result := FileExists(ExpandConstant('{userappdata}\Wispr Flow\flow.sqlite'));
end;

function EntornoListo: Boolean;
begin
  Result := FileExists(ExpandConstant('{app}\.venv\Scripts\pythonw.exe'));
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Codigo: Integer;
begin
  ExtractTemporaryFile('detener.ps1');
  Exec('powershell.exe', '-NoProfile -ExecutionPolicy Bypass -File "' + ExpandConstant('{tmp}\detener.ps1') + '"',
       '', SW_HIDE, ewWaitUntilTerminated, Codigo);
  Result := '';
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  Params: String;
  Codigo: Integer;
begin
  if CurStep = ssPostInstall then
  begin
    WizardForm.StatusLabel.Caption := CustomMessage('Deps');
    Params := '-NoProfile -ExecutionPolicy Bypass -File "' + ExpandConstant('{app}\instalador\configurar.ps1') +
              '" -App "' + ExpandConstant('{app}') + '"';
    if WizardIsTaskSelected('importwispr') then
      Params := Params + ' -ImportarWispr';
    if WizardSilent then
      Exec('powershell.exe', Params, '', SW_HIDE, ewWaitUntilTerminated, Codigo)
    else
      Exec('powershell.exe', Params, '', SW_SHOW, ewWaitUntilTerminated, Codigo);
    if (Codigo <> 0) and (not WizardSilent) then
      MsgBox(CustomMessage('DepsFailed'), mbError, MB_OK);
  end;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usPostUninstall then
    if not UninstallSilent then
      if MsgBox(CustomMessage('DeleteData'), mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES then
        DelTree(ExpandConstant('{localappdata}\YOW'), True, True, True);
end;
