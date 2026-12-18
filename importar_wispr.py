"""Importa tu diccionario y snippets de Wispr Flow (solo lectura) a diccionario.json."""

import json
import os
import sqlite3
from pathlib import Path

from rutas import DICC_PATH as DESTINO, preparar

ORIGEN = Path(os.environ["APPDATA"]) / "Wispr Flow" / "flow.sqlite"


def hay_wispr() -> bool:
    return ORIGEN.exists()


def leer_wispr() -> list[tuple[str, str | None]]:
    """Filas (frase, reemplazo) del diccionario de Wispr Flow, en solo lectura."""
    db = sqlite3.connect(f"file:{ORIGEN}?mode=ro", uri=True)
    try:
        cols = [r[1] for r in db.execute("PRAGMA table_info(Dictionary)")]
        filtro = " WHERE isDeleted = 0" if "isDeleted" in cols else ""
        return db.execute(f"SELECT phrase, replacement FROM Dictionary{filtro}").fetchall()
    finally:
        db.close()


def main():
    preparar()
    if not ORIGEN.exists():
        print(f"No encontré la base de Wispr Flow en {ORIGEN}")
        return
    filas = leer_wispr()

    actual = {"entradas": []}
    if DESTINO.exists():
        actual = json.loads(DESTINO.read_text(encoding="utf-8"))
    existentes = {e["frase"].lower() for e in actual["entradas"]}
    nuevas = 0
    for frase, reemplazo in filas:
        if frase and frase.lower() not in existentes:
            actual["entradas"].append({"frase": frase, "reemplazo": reemplazo})
            existentes.add(frase.lower())
            nuevas += 1
    DESTINO.write_text(json.dumps(actual, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Importadas {nuevas} entradas nuevas ({len(actual['entradas'])} en total) → {DESTINO.name}")


if __name__ == "__main__":
    main()
