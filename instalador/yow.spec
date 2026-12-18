# PyInstaller: compila YOW.exe (carpeta build\dist\YOW) — lo usa instalador\compilar.ps1
# -*- mode: python ; coding: utf-8 -*-
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs, collect_submodules

RAIZ = Path(SPECPATH).parent
SITE = Path(sys.prefix) / "Lib" / "site-packages"

# Solo las DLLs de CUDA que CTranslate2 carga de verdad (medido): ~740 MB en vez de ~2 GB
CUDA = [
    SITE / "nvidia" / "cublas" / "bin" / "cublas64_12.dll",
    SITE / "nvidia" / "cublas" / "bin" / "cublasLt64_12.dll",
    SITE / "nvidia" / "cudnn" / "bin" / "cudnn64_9.dll",
]
binarios = [(str(p), "cuda") for p in CUDA if p.exists()]
binarios += collect_dynamic_libs("ctranslate2")

datos = [
    (str(RAIZ / "config.default.json"), "."),
    (str(RAIZ / "diccionario.ejemplo.json"), "."),
    (str(RAIZ / "assets" / "yow.png"), "assets"),
    (str(RAIZ / "assets" / "yow.ico"), "assets"),
]
datos += collect_data_files("faster_whisper")   # modelo VAD (silero) en assets/
datos += collect_data_files("onnxruntime")
datos += collect_data_files("sv_ttk")           # tema Sun Valley (archivos .tcl e imágenes)

ocultos = ["pystray._win32", "keyboard._winkeyboard", "importar_wispr", "ajustes", "insertar", "PIL._tkinter_finder",
           "PIL.ImageTk", "darkdetect", "sv_ttk"]
ocultos += collect_submodules("faster_whisper")

a = Analysis(
    [str(RAIZ / "yow.py")],
    pathex=[str(RAIZ)],
    binaries=binarios,
    datas=datos,
    hiddenimports=ocultos,
    excludes=["torch", "matplotlib", "pandas", "scipy", "IPython", "pytest"],
    noarchive=False,
)
# PyInstaller vuelve a copiar cublasLt como dependencia de cublas en nvidia/…: ya están en cuda/
a.binaries = [b for b in a.binaries if not b[0].replace("\\", "/").startswith("nvidia/")]
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="YOW",
    icon=str(RAIZ / "assets" / "yow.ico"),
    console=False,
    version=str(Path(SPECPATH) / "version.txt"),
    upx=False,
)
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name="YOW")
