"""Dónde vive cada cosa.

- Modo portable: si junto al código hay un config.json (o un archivo "portable"), todo se guarda ahí.
- Modo instalado: config, diccionario, historial y modelos van a %LOCALAPPDATA%\\YOW.
"""

import os
import shutil
from pathlib import Path

CODIGO = Path(__file__).resolve().parent
PORTABLE = (CODIGO / "config.json").exists() or (CODIGO / "portable").exists()
RAIZ = CODIGO if PORTABLE else Path(os.environ.get("LOCALAPPDATA", Path.home())) / "YOW"
DATOS = RAIZ / "datos"
MODELOS = DATOS / "modelos"
CONFIG_PATH = RAIZ / "config.json"
DICC_PATH = RAIZ / "diccionario.json"
DB_PATH = DATOS / "historial.sqlite"
LOG_PATH = DATOS / "yow.log"
CONFIG_DEFECTO = CODIGO / "config.default.json"
DICC_EJEMPLO = CODIGO / "diccionario.ejemplo.json"
ICONO_PNG = CODIGO / "assets" / "yow.png"


def preparar():
    DATOS.mkdir(parents=True, exist_ok=True)
    if not CONFIG_PATH.exists() and CONFIG_DEFECTO.exists():
        shutil.copyfile(CONFIG_DEFECTO, CONFIG_PATH)
    if not DICC_PATH.exists() and DICC_EJEMPLO.exists():
        shutil.copyfile(DICC_EJEMPLO, DICC_PATH)
