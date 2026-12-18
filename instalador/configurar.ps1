# YOW · prepara el entorno de Python, instala dependencias y descarga el modelo de Whisper.
# Lo ejecuta el instalador, pero también puedes correrlo a mano:  powershell -File configurar.ps1 -App "C:\ruta\a\YOW"
param(
    [string]$App = (Split-Path -Parent $PSScriptRoot),
    [switch]$ImportarWispr
)
$ErrorActionPreference = "Continue"
try { $Host.UI.RawUI.WindowTitle = "YOW - instalando dependencias" } catch {}
$App = (Resolve-Path $App).Path

function Fallo($msg) {
    Write-Host ""
    Write-Host "ERROR: $msg" -ForegroundColor Red
    Write-Host "Puedes reintentar luego con:  powershell -ExecutionPolicy Bypass -File `"$App\instalador\configurar.ps1`""
    Read-Host "Pulsa Enter para cerrar"
    exit 1
}
function Paso($msg) { Write-Host ""; Write-Host "==> $msg" -ForegroundColor Cyan }

Write-Host "YOW - Your Own Whisper" -ForegroundColor Magenta
Write-Host "Dictado por voz 100 % local. Esto puede tardar varios minutos la primera vez."

function Version-Ok($exe) {
    if (-not $exe -or -not (Test-Path $exe) -or $exe -like "*WindowsApps*") { return $false }
    $v = & $exe -c "import sys; print('%d.%d' % sys.version_info[:2])" 2>$null
    return ($LASTEXITCODE -eq 0 -and $v -in @("3.10", "3.11", "3.12", "3.13"))
}

function Buscar-Python {
    if (Get-Command py -ErrorAction SilentlyContinue) {
        foreach ($v in "3.12", "3.13", "3.11", "3.10") {
            $p = & py "-$v" -c "import sys; print(sys.executable)" 2>$null
            if ($LASTEXITCODE -eq 0 -and $p -and (Version-Ok $p.Trim())) { return $p.Trim() }
        }
    }
    foreach ($v in "312", "313", "311", "310") {
        $p = Join-Path $env:LOCALAPPDATA "Programs\Python\Python$v\python.exe"
        if (Version-Ok $p) { return $p }
    }
    $p = (Get-Command python -ErrorAction SilentlyContinue).Source
    if (Version-Ok $p) { return $p }
    return $null
}

Paso "Buscando Python 3.10 - 3.13"
$py = Buscar-Python
if (-not $py) {
    Write-Host "YOW necesita Python 3.12 (gratuito, de python.org) y no lo encontre."
    $r = Read-Host "Instalarlo ahora con winget? Se aceptara la licencia de Python. [S/n]"
    if ($r -match "^(n|no)$") { Fallo "Instala Python 3.12 desde https://www.python.org/downloads/ y vuelve a ejecutar el instalador." }
    if (-not (Get-Command winget -ErrorAction SilentlyContinue)) { Fallo "No tengo winget. Instala Python 3.12 desde https://www.python.org/downloads/" }
    winget install -e --id Python.Python.3.12 --scope user --accept-package-agreements --accept-source-agreements
    $py = Buscar-Python
    if (-not $py) { Fallo "Python se instalo pero no lo encuentro. Reinicia sesion y ejecuta el instalador de nuevo." }
}
Write-Host "Usando $py"

$vpy = Join-Path $App ".venv\Scripts\python.exe"
if (-not (Test-Path $vpy)) {
    Paso "Creando entorno virtual"
    & $py -m venv (Join-Path $App ".venv")
    if ($LASTEXITCODE -ne 0 -or -not (Test-Path $vpy)) { Fallo "No pude crear el entorno virtual." }
}
& $vpy -c "import tkinter" 2>$null
if ($LASTEXITCODE -ne 0) { Fallo "Tu Python no trae tkinter. Instala Python desde python.org (marca 'tcl/tk')." }

Paso "Instalando dependencias"
& $vpy -m pip install --upgrade pip --disable-pip-version-check -q
& $vpy -m pip install --disable-pip-version-check -r (Join-Path $App "requirements.txt")
if ($LASTEXITCODE -ne 0) { Fallo "Fallo la instalacion de dependencias (revisa tu conexion)." }

if (Get-Command nvidia-smi -ErrorAction SilentlyContinue) {
    Paso "GPU NVIDIA detectada: instalando librerias CUDA (~1,3 GB)"
    & $vpy -m pip install --disable-pip-version-check nvidia-cublas-cu12 "nvidia-cudnn-cu12==9.*"
    if ($LASTEXITCODE -ne 0) { Write-Host "No se pudieron instalar las librerias CUDA: YOW usara la CPU." -ForegroundColor Yellow }
} else {
    Write-Host "Sin GPU NVIDIA: YOW usara la CPU." -ForegroundColor Yellow
}

Paso "Descargando el modelo de Whisper (solo la primera vez)"
& $vpy (Join-Path $App "yow.py") --descargar-modelo
if ($LASTEXITCODE -ne 0) { Write-Host "No se pudo descargar el modelo ahora; YOW lo intentara al abrirse." -ForegroundColor Yellow }

if ($ImportarWispr) {
    Paso "Importando diccionario de Wispr Flow"
    & $vpy (Join-Path $App "importar_wispr.py")
}

Write-Host ""
Write-Host "Listo. Manten Ctrl+Win, habla y suelta." -ForegroundColor Green
Start-Sleep -Seconds 3
exit 0
