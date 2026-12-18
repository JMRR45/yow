; Instalador de YOW (Your Own Whisper) — compilar con:  powershell -File instalador\compilar.ps1
; Empaqueta YOW.exe ya compilado (PyInstaller, con CUDA incluido) y descarga el modelo de Whisper.

#define AppVer GetEnv("YOW_VERSION")
#if AppVer == ""
  #define AppVer "1.1.0"
#endif
#define AppUrl "https://github.com/JMRR45/yow"
#ifndef DistDir
  #define DistDir "..\build\dist\YOW"
#endif

; Modelos (revisiones fijas de Hugging Face + SHA-256 de model.bin)
#define HfGpu "https://huggingface.co/dropbox-dash/faster-whisper-large-v3-turbo/resolve/0a363e9161cbc7ed1431c9597a8ceaf0c4f78fcf/"
#define ShaGpu "e76620f83d5f5b69efd3d87e3dc180c1bd21df9fbebacfd4335e5e1efcc018da"
#define HfCpu "https://huggingface.co/Systran/faster-whisper-small/resolve/536b0662742c02347bc0e980a01041f333bce120/"
#define ShaCpu "3e305921506d8872816023e4c273e75d2419fb89b24da97b4fe7bce14170d671"

[Setup]
AppId={{7C1E5B9A-3F42-4D8E-9B6A-0A7F2E4C9D11}
AppName=YOW
AppVersion={#AppVer}
AppVerName=YOW {#AppVer}
AppPublisher=JMRR45
AppPublisherURL={#AppUrl}
AppSupportURL={#AppUrl}/issues
AppUpdatesURL={#AppUrl}/releases
VersionInfoVersion={#AppVer}
VersionInfoDescription=YOW - Your Own Whisper (instalador)
DefaultDirName={localappdata}\Programs\YOW
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=..\dist
OutputBaseFilename=YOW-Setup-{#AppVer}
SetupIconFile=..\assets\yow.ico
UninstallDisplayIcon={app}\YOW.exe
UninstallDisplayName=YOW - Your Own Whisper
WizardStyle=modern
Compression=lzma2/max
SolidCompression=yes
LZMANumBlockThreads=8
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
CloseApplications=yes
RestartApplications=no
ExtraDiskSpaceRequired=1700000000

[Languages]
Name: "es"; MessagesFile: "compiler:Languages\Spanish.isl"
Name: "en"; MessagesFile: "compiler:Default.isl"

[CustomMessages]
es.Startup=Iniciar YOW con Windows
en.Startup=Start YOW with Windows
es.ImportWispr=Importar mi diccionario y snippets de Wispr Flow
en.ImportWispr=Import my Wispr Flow dictionary and snippets
es.ModelGpu=Descargando el modelo de Whisper para GPU NVIDIA (1,6 GB)...
en.ModelGpu=Downloading the Whisper model for NVIDIA GPU (1.6 GB)...
es.ModelCpu=Descargando el modelo de Whisper para CPU (480 MB)...
en.ModelCpu=Downloading the Whisper model for CPU (480 MB)...
es.DownloadFailed=No se pudo descargar el modelo ahora. YOW lo descargara la primera vez que lo abras.
en.DownloadFailed=The model could not be downloaded now. YOW will download it the first time you open it.
es.DeleteData=¿Borrar tambien tu configuracion, diccionario, historial y modelos descargados (%LOCALAPPDATA%\YOW)?
en.DeleteData=Also delete your settings, dictionary, history and downloaded models (%LOCALAPPDATA%\YOW)?
es.BadDir=Esa carpeta ya tiene otros archivos.%n%nPara no tocar nada tuyo, elige una carpeta vacía o nueva (por ejemplo, la que propone el instalador).
en.BadDir=That folder already contains other files.%n%nTo avoid touching anything of yours, choose an empty or new folder (for example, the one the installer suggests).
es.Launch=Abrir YOW
en.Launch=Launch YOW

[Tasks]
Name: "startup"; Description: "{cm:Startup}"
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked
Name: "importwispr"; Description: "{cm:ImportWispr}"; Check: WisprInstalado

[InstallDelete]
; restos de la versión 1.0 (basada en scripts de Python), SOLO si la carpeta es una instalación de YOW 1.0
Type: filesandordirs; Name: "{app}\.venv"; Check: EsYOW10
Type: filesandordirs; Name: "{app}\instalador"; Check: EsYOW10
Type: filesandordirs; Name: "{app}\__pycache__"; Check: EsYOW10
Type: files; Name: "{app}\yow.py"; Check: EsYOW10
Type: files; Name: "{app}\rutas.py"; Check: EsYOW10
Type: files; Name: "{app}\importar_wispr.py"; Check: EsYOW10
Type: files; Name: "{app}\requirements.txt"; Check: EsYOW10
Type: files; Name: "{app}\config.default.json"; Check: EsYOW10
Type: files; Name: "{app}\diccionario.ejemplo.json"; Check: EsYOW10
; versión anterior de la app compilada
Type: filesandordirs; Name: "{app}\_internal"; Check: EsInstalacionYOW

[Files]
Source: "{#DistDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs; Excludes: "portable,datos\*,config.json,diccionario.json"
Source: "..\README.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\LICENSE"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\YOW"; Filename: "{app}\YOW.exe"; WorkingDir: "{app}"; Comment: "Your Own Whisper - dictado por voz local"
Name: "{autodesktop}\YOW"; Filename: "{app}\YOW.exe"; WorkingDir: "{app}"; Tasks: desktopicon
Name: "{userstartup}\YOW"; Filename: "{app}\YOW.exe"; WorkingDir: "{app}"; Tasks: startup

[Run]
Filename: "{app}\YOW.exe"; Description: "{cm:Launch}"; Flags: postinstall nowait skipifsilent

[UninstallRun]
Filename: "{sys}\taskkill.exe"; Parameters: "/F /IM YOW.exe"; Flags: runhidden; RunOnceId: "CerrarYOW"

[Code]
var
  DownloadPage: TDownloadWizardPage;
  ModeloDescargado: Boolean;

function EsRepositorio(const Dir: String): Boolean;
begin
  Result := DirExists(AddBackslash(Dir) + '.git');
end;

{ ¿La carpeta es una instalación previa de YOW (y no un proyecto)? }
function EsInstalacionYOWEn(const Dir: String): Boolean;
var
  D: String;
begin
  D := AddBackslash(Dir);
  Result := FileExists(D + 'unins000.dat') and
            (FileExists(D + 'YOW.exe') or FileExists(D + 'instalador\configurar.ps1')) and
            (not EsRepositorio(Dir));
end;

function EsInstalacionYOW: Boolean;
begin
  Result := EsInstalacionYOWEn(ExpandConstant('{app}'));
end;

function EsYOW10: Boolean;
begin
  Result := EsInstalacionYOW and FileExists(ExpandConstant('{app}\instalador\configurar.ps1'));
end;

function CarpetaVacia(const Dir: String): Boolean;
var
  F: TFindRec;
begin
  Result := True;
  if FindFirst(AddBackslash(Dir) + '*', F) then
  try
    repeat
      if (F.Name <> '.') and (F.Name <> '..') then
      begin
        Result := False;
        Exit;
      end;
    until not FindNext(F);
  finally
    FindClose(F);
  end;
end;

function CarpetaAceptable(const Dir: String): Boolean;
begin
  Result := (not DirExists(Dir)) or CarpetaVacia(Dir) or EsInstalacionYOWEn(Dir);
end;

function WisprInstalado: Boolean;
begin
  Result := FileExists(ExpandConstant('{userappdata}\Wispr Flow\flow.sqlite'));
end;

function HayNvidia: Boolean;
begin
  { nvcuda.dll lo instala el driver de NVIDIA }
  Result := FileExists(ExpandConstant('{sys}\nvcuda.dll'));
end;

function NombreModelo: String;
begin
  if HayNvidia then Result := 'large-v3-turbo' else Result := 'small';
end;

function CarpetaModelo: String;
begin
  Result := ExpandConstant('{localappdata}\YOW\datos\modelos\') + NombreModelo;
end;

function ModeloYaEsta: Boolean;
begin
  Result := FileExists(CarpetaModelo + '\model.bin');
end;

procedure InitializeWizard;
begin
  DownloadPage := CreateDownloadPage(SetupMessage(msgWizardPreparing), '', nil);
  { si una versión anterior se instaló en una carpeta que no sirve (p. ej. un proyecto), proponemos la normal }
  if not CarpetaAceptable(WizardForm.DirEdit.Text) then
    WizardForm.DirEdit.Text := ExpandConstant('{localappdata}\Programs\YOW');
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  { también protege las instalaciones silenciosas con /DIR= }
  if CarpetaAceptable(ExpandConstant('{app}')) then
    Result := ''
  else
    Result := CustomMessage('BadDir');
end;

procedure AgregarArchivos;
begin
  DownloadPage.Clear;
  if HayNvidia then
  begin
    DownloadPage.Msg1Label.Caption := CustomMessage('ModelGpu');
    DownloadPage.Add('{#HfGpu}model.bin', 'model.bin', '{#ShaGpu}');
    DownloadPage.Add('{#HfGpu}config.json', 'config.json', '');
    DownloadPage.Add('{#HfGpu}preprocessor_config.json', 'preprocessor_config.json', '');
    DownloadPage.Add('{#HfGpu}tokenizer.json', 'tokenizer.json', '');
    DownloadPage.Add('{#HfGpu}vocabulary.json', 'vocabulary.json', '');
  end else
  begin
    DownloadPage.Msg1Label.Caption := CustomMessage('ModelCpu');
    DownloadPage.Add('{#HfCpu}model.bin', 'model.bin', '{#ShaCpu}');
    DownloadPage.Add('{#HfCpu}config.json', 'config.json', '');
    DownloadPage.Add('{#HfCpu}tokenizer.json', 'tokenizer.json', '');
    DownloadPage.Add('{#HfCpu}vocabulary.txt', 'vocabulary.txt', '');
  end;
end;

function NextButtonClick(CurPageID: Integer): Boolean;
begin
  Result := True;
  if (CurPageID = wpSelectDir) and (not CarpetaAceptable(WizardDirValue)) then
  begin
    SuppressibleMsgBox(CustomMessage('BadDir'), mbError, MB_OK, IDOK);
    Result := False;
    Exit;
  end;
  if (CurPageID = wpReady) and (not ModeloYaEsta) then
  begin
    AgregarArchivos;
    DownloadPage.Show;
    try
      try
        DownloadPage.Download;
        ModeloDescargado := True;
      except
        if not DownloadPage.AbortedByUser then
          SuppressibleMsgBox(AddPeriod(GetExceptionMessage) + #13#10#13#10 + CustomMessage('DownloadFailed'),
                             mbInformation, MB_OK, IDOK);
      end;
    finally
      DownloadPage.Hide;
    end;
  end;
end;

procedure MoverArchivo(const Nombre: String);
var
  Origen, Destino: String;
begin
  Origen := ExpandConstant('{tmp}\') + Nombre;
  Destino := CarpetaModelo + '\' + Nombre;
  if FileExists(Origen) then
  begin
    DeleteFile(Destino);
    if not RenameFile(Origen, Destino) then
      FileCopy(Origen, Destino, False);
  end;
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  Codigo: Integer;
begin
  if CurStep = ssInstall then
    Exec(ExpandConstant('{sys}\taskkill.exe'), '/F /IM YOW.exe', '', SW_HIDE, ewWaitUntilTerminated, Codigo);
  if CurStep = ssPostInstall then
  begin
    if ModeloDescargado then
    begin
      ForceDirectories(CarpetaModelo);
      MoverArchivo('model.bin');
      MoverArchivo('config.json');
      MoverArchivo('preprocessor_config.json');
      MoverArchivo('tokenizer.json');
      MoverArchivo('vocabulary.json');
      MoverArchivo('vocabulary.txt');
    end;
    if WizardIsTaskSelected('importwispr') then
      Exec(ExpandConstant('{app}\YOW.exe'), '--importar-wispr', '', SW_HIDE, ewWaitUntilTerminated, Codigo);
  end;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usPostUninstall then
    if not UninstallSilent then
      if MsgBox(CustomMessage('DeleteData'), mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES then
        DelTree(ExpandConstant('{localappdata}\YOW'), True, True, True);
end;
