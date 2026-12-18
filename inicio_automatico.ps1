# Modo portable: crea (o con -Quitar elimina) un acceso directo en la carpeta Inicio de Windows.
# (Con el instalador no hace falta: tiene la casilla "Iniciar YOW con Windows".)
param([switch]$Quitar)
$lnk = Join-Path ([Environment]::GetFolderPath("Startup")) "YOW.lnk"
if ($Quitar) { Remove-Item $lnk -ErrorAction SilentlyContinue; "Quitado del inicio."; return }
$sh = New-Object -ComObject WScript.Shell
$s = $sh.CreateShortcut($lnk)
$s.TargetPath = Join-Path $PSScriptRoot ".venv\Scripts\pythonw.exe"
$s.Arguments = '"' + (Join-Path $PSScriptRoot "yow.py") + '"'
$s.WorkingDirectory = $PSScriptRoot
$s.IconLocation = Join-Path $PSScriptRoot "assets\yow.ico"
$s.Save()
"YOW arrancara al iniciar sesion: $lnk"
