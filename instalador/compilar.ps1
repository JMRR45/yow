# Compila YOW.exe (PyInstaller) y genera dist\YOW-Setup-<versión>.exe (Inno Setup 6).
# Requisitos: el entorno .venv con requirements.txt, pyinstaller y las ruedas CUDA (nvidia-cublas-cu12, nvidia-cudnn-cu12).
$ErrorActionPreference = "Stop"
$raiz = Split-Path -Parent $PSScriptRoot
Set-Location $raiz
$py = Join-Path $raiz ".venv\Scripts\python.exe"
if (-not (Test-Path $py)) { throw "Falta .venv: ejecuta instalador\configurar.ps1 -App . y luego pip install pyinstaller" }

$iscc = @(
    (Get-Command iscc -ErrorAction SilentlyContinue).Source,
    "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe",
    "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
    "$env:ProgramFiles\Inno Setup 6\ISCC.exe"
) | Where-Object { $_ -and (Test-Path $_) } | Select-Object -First 1
if (-not $iscc) { throw "No encuentro Inno Setup 6. Instálalo con: winget install JRSoftware.InnoSetup" }

$env:YOW_VERSION = (& $py (Join-Path $raiz "yow.py") --version).Trim()
Write-Host "YOW $env:YOW_VERSION" -ForegroundColor Magenta

# cada versión en su carpeta: así un YOW.exe de prueba abierto no bloquea la compilación
$dist = "build\dist-$env:YOW_VERSION"
Write-Host "==> PyInstaller → $dist" -ForegroundColor Cyan
& $py -m PyInstaller --noconfirm --log-level WARN --distpath $dist --workpath build\work instalador\yow.spec
if ($LASTEXITCODE -ne 0) { throw "PyInstaller falló" }

Write-Host "==> Inno Setup" -ForegroundColor Cyan
& $iscc /Q "/DDistDir=$(Join-Path $raiz "$dist\YOW")" (Join-Path $PSScriptRoot "yow.iss")
if ($LASTEXITCODE -ne 0) { throw "ISCC falló" }
Get-Item (Join-Path $raiz "dist\YOW-Setup-$env:YOW_VERSION.exe")
