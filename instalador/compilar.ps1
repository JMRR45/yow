# Genera dist\YOW-Setup-<versión>.exe con Inno Setup 6.
$ErrorActionPreference = "Stop"
$raiz = Split-Path -Parent $PSScriptRoot
$iscc = @(
    (Get-Command iscc -ErrorAction SilentlyContinue).Source,
    "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe",
    "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
    "$env:ProgramFiles\Inno Setup 6\ISCC.exe"
) | Where-Object { $_ -and (Test-Path $_) } | Select-Object -First 1
if (-not $iscc) { throw "No encuentro Inno Setup 6. Instálalo con: winget install JRSoftware.InnoSetup" }

$py = Join-Path $raiz ".venv\Scripts\python.exe"
if (-not (Test-Path $py)) { $py = "python" }
$env:YOW_VERSION = (& $py (Join-Path $raiz "yow.py") --version).Trim()
& $iscc /Q (Join-Path $PSScriptRoot "yow.iss")
if ($LASTEXITCODE -ne 0) { throw "ISCC falló" }
Get-Item (Join-Path $raiz "dist\YOW-Setup-$env:YOW_VERSION.exe")
