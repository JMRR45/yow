"""Ventana de ajustes de YOW (tkinter + tema Sun Valley, estilo Windows 11).

Se abre desde la bandeja (clic izquierdo o "Ajustes…") o volviendo a abrir YOW desde el menú Inicio.
Todo corre en el hilo de la interfaz; el hook de teclado nos manda las teclas por app.captura / app.en_ui.
"""

from __future__ import annotations

import copy
import ctypes
import json
import os
import sqlite3
import subprocess
import sys
import threading
import tkinter as tk
import webbrowser
from pathlib import Path
from tkinter import messagebox, ttk

from rutas import CODIGO, CONFIG_PATH, DB_PATH, DICC_PATH, LOG_PATH, RAIZ

URL_REPO = "https://github.com/JMRR45/yow"
ICONO_ICO = CODIGO / "assets" / "yow.ico"
ICONO_PNG = CODIGO / "assets" / "yow.png"

IDIOMAS = [("Español", "es"), ("English", "en"), ("Detectar automáticamente", "auto"), ("Português", "pt"),
           ("Français", "fr"), ("Deutsch", "de"), ("Italiano", "it")]
DISPOSITIVOS = [("Automático (GPU si hay, si no CPU)", "auto"), ("GPU NVIDIA (CUDA)", "cuda"), ("Solo CPU", "cpu")]
MODELOS_GPU = [("large-v3-turbo · recomendado", "large-v3-turbo"), ("large-v3 · más preciso, más lento", "large-v3"),
               ("medium", "medium"), ("small · rápido", "small")]
MODELOS_CPU = [("small · recomendado", "small"), ("base · más rápido", "base"), ("tiny · el más rápido", "tiny"),
               ("medium · más preciso, lento", "medium")]
ESTILOS = [("Natural", "natural"), ("Formal", "formal"), ("Casual", "casual")]
ATAJOS = [
    ("mantener_para_dictar", "Mantener para dictar", "Mantén pulsado, habla y suelta."),
    ("manos_libres", "Manos libres", "Debe incluir el atajo de dictar. Se detiene con el atajo de dictar."),
    ("modo_comando", "Modo comando", "Debe incluir el atajo de dictar. Reescribe el texto seleccionado (IA local)."),
    ("pegar_ultimo", "Pegar último texto", "Vuelve a pegar la última transcripción."),
    ("cancelar", "Cancelar", "Descarta lo que estás dictando."),
]
ORDEN_MODS = ["ctrl", "alt", "shift", "win"]
NOMBRES_TECLA = {"ctrl": "Ctrl", "alt": "Alt", "shift": "Shift", "win": "Win", "space": "Espacio", "esc": "Esc",
                 "enter": "Enter", "tab": "Tab"}

user32 = ctypes.windll.user32


def _mostrar_atajo(s: str) -> str:
    return " + ".join(NOMBRES_TECLA.get(p, p.upper() if len(p) == 1 else p.capitalize()) for p in s.split("+") if p)


def _combo_a_texto(teclas: set[str]) -> str:
    mods = [m for m in ORDEN_MODS if m in teclas]
    resto = sorted(t for t in teclas if t not in ORDEN_MODS)
    return "+".join(mods + resto)


def _etiqueta(lista, valor):
    for et, v in lista:
        if v == valor:
            return et
    return valor or ""


def _valor(lista, etiqueta):
    for et, v in lista:
        if et == etiqueta:
            return v
    return etiqueta


# ─────────────────────────── inicio con Windows ───────────────────────────

def _carpeta_inicio() -> Path:
    buf = ctypes.create_unicode_buffer(260)
    ctypes.windll.shell32.SHGetFolderPathW(None, 7, None, 0, buf)  # CSIDL_STARTUP
    return Path(buf.value)


def _acceso_inicio() -> Path:
    return _carpeta_inicio() / "YOW.lnk"  # mismo nombre que crea el instalador


def _destino_yow() -> tuple[str, str]:
    if getattr(sys, "frozen", False):
        return sys.executable, ""
    pyw = Path(sys.executable).with_name("pythonw.exe")
    return str(pyw if pyw.exists() else sys.executable), f'"{Path(__file__).with_name("yow.py")}"'


def _poner_inicio(activar: bool):
    lnk = _acceso_inicio()
    if not activar:
        lnk.unlink(missing_ok=True)
        return
    destino, args = _destino_yow()
    ps = (
        "$s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:YOW_LNK);"
        "$s.TargetPath=$env:YOW_DEST;$s.Arguments=$env:YOW_ARGS;$s.WorkingDirectory=$env:YOW_DIR;"
        "$s.IconLocation=$env:YOW_ICO;$s.Save()"
    )
    env = dict(os.environ, YOW_LNK=str(lnk), YOW_DEST=destino, YOW_ARGS=args, YOW_DIR=str(Path(destino).parent),
               YOW_ICO=str(ICONO_ICO if not getattr(sys, "frozen", False) else destino))
    subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps], env=env,
                   creationflags=0x08000000, timeout=20, check=False)


# ─────────────────────────── ventana ───────────────────────────

class VentanaAjustes:
    _actual: "VentanaAjustes | None" = None

    @classmethod
    def abrir(cls, root: tk.Tk, app, pestana: str | None = None):
        if cls._actual is not None:
            try:
                if cls._actual.win.winfo_exists():
                    cls._actual.mostrar(pestana)
                    return
            except tk.TclError:
                pass
        cls._actual = cls(root, app)
        cls._actual.mostrar(pestana)

    def __init__(self, root: tk.Tk, app):
        self.app = app
        self.cfg = copy.deepcopy(app.cfg)
        self.entradas = [dict(e) for e in app.dicc]
        self.win = win = tk.Toplevel(root)
        win.withdraw()
        win.title("YOW · Ajustes")
        try:
            win.iconbitmap(str(ICONO_ICO))
        except tk.TclError:
            pass
        self._tema(root)

        s = max(1.0, win.winfo_fpixels("1i") / 96)
        w, h = int(820 * s), int(720 * s)
        win.geometry(f"{w}x{h}+{(win.winfo_screenwidth() - w) // 2}+{(win.winfo_screenheight() - h) // 2}")
        win.minsize(int(700 * s), int(560 * s))
        win.protocol("WM_DELETE_WINDOW", self.cerrar)

        cont = ttk.Frame(win, padding=(16, 12, 16, 12))
        cont.pack(fill="both", expand=True)
        barra = ttk.Frame(cont, padding=(0, 12, 0, 0))
        barra.pack(side="bottom", fill="x")  # primero, para que las pestañas nunca la empujen fuera
        self.nb = ttk.Notebook(cont)
        self.nb.pack(fill="both", expand=True)
        self.pestanas = {}
        for clave, titulo, constructor in [
            ("general", "General", self._tab_general),
            ("dictado", "Dictado", self._tab_dictado),
            ("diccionario", "Diccionario", self._tab_diccionario),
            ("ia", "IA local", self._tab_ia),
            ("historial", "Historial", self._tab_historial),
            ("acerca", "Acerca de", self._tab_acerca),
        ]:
            f = ttk.Frame(self.nb, padding=18)
            constructor(f)
            self.nb.add(f, text=titulo)
            self.pestanas[clave] = f

        self.lbl_estado = ttk.Label(barra, text=self._texto_estado(), foreground="#888888")
        self.lbl_estado.pack(side="left")
        ttk.Button(barra, text="Guardar", style="Accent.TButton", command=self.guardar, width=12).pack(side="right")
        ttk.Button(barra, text="Cancelar", command=self.cerrar, width=12).pack(side="right", padx=(0, 8))
        win.bind("<Control-s>", lambda _e: self.guardar())

    # — apariencia —
    def _tema(self, root):
        try:
            import sv_ttk

            try:
                import darkdetect

                modo = (darkdetect.theme() or "light").lower()
            except Exception:  # noqa: BLE001
                modo = "light"
            if getattr(root, "_yow_tema", None) != modo:
                sv_ttk.set_theme(modo, root)
                root._yow_tema = modo
        except Exception:  # noqa: BLE001
            ttk.Style(root).theme_use("vista")

    def _en_barra_de_tareas(self):
        """Toplevel 'propiedad' de la barra flotante: le damos su botón en la barra de tareas."""
        try:
            hwnd = user32.GetParent(self.win.winfo_id())
            ex = user32.GetWindowLongW(hwnd, -20)
            user32.SetWindowLongW(hwnd, -20, (ex & ~0x80) | 0x40000)  # quita TOOLWINDOW, pone APPWINDOW
        except Exception:  # noqa: BLE001
            pass

    def mostrar(self, pestana: str | None = None):
        if pestana in self.pestanas:
            self.nb.select(self.pestanas[pestana])
            if pestana == "historial":
                self._cargar_historial()
        self.win.deiconify()
        self._en_barra_de_tareas()
        self.win.lift()
        self.win.attributes("-topmost", True)
        self.win.after(400, lambda: self.win.attributes("-topmost", False))
        self.win.focus_force()

    def _texto_estado(self) -> str:
        t = self.app.trans
        if t.listo.is_set():
            return f"YOW está listo · {'GPU' if t.dispositivo == 'cuda' else 'CPU'}"
        return "Cargando el modelo de Whisper…"

    @staticmethod
    def _seccion(padre, texto, fila):
        ttk.Label(padre, text=texto, font=("Segoe UI Semibold", 11)).grid(
            row=fila, column=0, columnspan=3, sticky="w", pady=(14 if fila else 0, 6))

    @staticmethod
    def _ayuda(padre, texto, fila, col=1):
        ttk.Label(padre, text=texto, foreground="#8a8a8a", wraplength=440, justify="left").grid(
            row=fila, column=col, columnspan=3 - col, sticky="w", pady=(0, 6))

    # ─────────── General ───────────
    def _tab_general(self, f):
        f.columnconfigure(1, weight=1)
        self._seccion(f, "Atajos de teclado", 0)
        self.v_atajos: dict[str, tk.StringVar] = {}
        self.b_atajos: dict[str, ttk.Button] = {}
        fila = 1
        for clave, nombre, ayuda in ATAJOS:
            ttk.Label(f, text=nombre).grid(row=fila, column=0, sticky="w", padx=(0, 16), pady=(4, 0))
            v = tk.StringVar(value=_mostrar_atajo(self.cfg["atajos"].get(clave, "")))
            v.crudo = self.cfg["atajos"].get(clave, "")
            self.v_atajos[clave] = v
            e = ttk.Entry(f, textvariable=v, state="readonly", width=26)
            e.grid(row=fila, column=1, sticky="w", pady=(4, 0))
            b = ttk.Button(f, text="Cambiar", width=14, command=lambda c=clave: self._grabar_atajo(c))
            b.grid(row=fila, column=2, sticky="e", pady=(4, 0))
            self.b_atajos[clave] = b
            self._ayuda(f, ayuda, fila + 1)
            fila += 2

        self._seccion(f, "Micrófono y sonido", fila)
        fila += 1
        self.mics = self._listar_mics()
        ttk.Label(f, text="Micrófono").grid(row=fila, column=0, sticky="w", padx=(0, 16))
        actual = self.cfg["audio"].get("dispositivo_mic")
        self.v_mic = tk.StringVar(value=_etiqueta(self.mics, actual) if actual else self.mics[0][0])
        ttk.Combobox(f, textvariable=self.v_mic, values=[m[0] for m in self.mics], state="readonly", width=46).grid(
            row=fila, column=1, columnspan=2, sticky="w")
        fila += 1
        self.v_sonidos = tk.BooleanVar(value=self.cfg["audio"].get("sonidos", True))
        ttk.Checkbutton(f, text="Sonidos al empezar y terminar de dictar", variable=self.v_sonidos).grid(
            row=fila, column=0, columnspan=3, sticky="w", pady=(10, 0))
        fila += 1

        self._seccion(f, "Sistema", fila)
        fila += 1
        self._inicio_antes = _acceso_inicio().exists()
        self.v_inicio = tk.BooleanVar(value=self._inicio_antes)
        ttk.Checkbutton(f, text="Iniciar YOW con Windows", variable=self.v_inicio).grid(
            row=fila, column=0, columnspan=3, sticky="w")
        fila += 1
        self.v_portapapeles = tk.BooleanVar(value=self.cfg["pegado"].get("restaurar_portapapeles", True))
        ttk.Checkbutton(f, text="Restaurar el portapapeles después de pegar", variable=self.v_portapapeles).grid(
            row=fila, column=0, columnspan=3, sticky="w", pady=(6, 0))

    def _listar_mics(self):
        mics = [("Predeterminado de Windows", None)]
        try:
            import sounddevice as sd

            api = sd.default.hostapi
            vistos = set()
            for d in sd.query_devices():
                if d["max_input_channels"] > 0 and d["hostapi"] == api and d["name"] not in vistos:
                    vistos.add(d["name"])
                    mics.append((d["name"], d["name"]))
        except Exception:  # noqa: BLE001
            pass
        return mics

    def _grabar_atajo(self, clave: str):
        if self.app.captura is not None:
            return
        boton = self.b_atajos[clave]
        boton.configure(text="Pulsa el atajo…", style="Accent.TButton")
        abajo: set[str] = set()
        maximo: set[str] = set()
        estado = {"hecho": False}

        def terminar(combo: str | None):
            if estado["hecho"]:
                return
            estado["hecho"] = True
            self.app.captura = None
            boton.configure(text="Cambiar", style="TButton")
            if combo:
                v = self.v_atajos[clave]
                v.crudo = combo
                v.set(_mostrar_atajo(combo))

        def captura(t: str, tipo: str):  # corre en el hilo del hook de teclado
            if tipo == "down":
                abajo.add(t)
                maximo.update(abajo)
                if "win" in abajo:  # tecla fantasma (VK 0xE8) para que Windows no abra el menú Inicio
                    user32.keybd_event(0xE8, 0, 0, 0)
                    user32.keybd_event(0xE8, 0, 2, 0)
            else:
                abajo.discard(t)
                if not abajo and maximo:
                    combo = _combo_a_texto(maximo)
                    self.app.en_ui(lambda: terminar(combo))

        self.app.captura = captura
        self.win.after(10000, lambda: terminar(None))  # sin teclas en 10 s → se cancela

    # ─────────── Dictado ───────────
    def _tab_dictado(self, f):
        f.columnconfigure(1, weight=1)
        w = self.cfg["whisper"]
        self._seccion(f, "Reconocimiento de voz", 0)
        self.v_idioma = self._combo(f, 1, "Idioma", IDIOMAS, w.get("idioma", "es"))
        self.v_disp = self._combo(f, 2, "Procesar en", DISPOSITIVOS, w.get("dispositivo", "auto"))
        self.v_mod_gpu = self._combo(f, 3, "Modelo (GPU)", MODELOS_GPU, w.get("modelo", "large-v3-turbo"))
        self.v_mod_cpu = self._combo(f, 4, "Modelo (CPU)", MODELOS_CPU, w.get("modelo_cpu", "small"))
        self._ayuda(f, "Cambiar de modelo o de dispositivo reinicia YOW; un modelo nuevo se descarga la primera vez.", 5)
        ttk.Label(f, text="Precisión").grid(row=6, column=0, sticky="w", padx=(0, 16), pady=(6, 0))
        self.v_beam = tk.IntVar(value=int(w.get("beam_size", 5)))
        rf = ttk.Frame(f)
        rf.grid(row=6, column=1, sticky="w", pady=(6, 0))
        ttk.Radiobutton(rf, text="Máxima", value=5, variable=self.v_beam).pack(side="left", padx=(0, 16))
        ttk.Radiobutton(rf, text="Más rápida", value=1, variable=self.v_beam).pack(side="left")
        self.v_vad = tk.BooleanVar(value=w.get("vad", True))
        ttk.Checkbutton(f, text="Ignorar silencios y ruido de fondo (VAD)", variable=self.v_vad).grid(
            row=7, column=0, columnspan=3, sticky="w", pady=(10, 0))

        fo = self.cfg["formato"]
        self._seccion(f, "Formato del texto", 8)
        self.v_muletillas = tk.BooleanVar(value=fo.get("quitar_muletillas", True))
        self.v_comandos = tk.BooleanVar(value=fo.get("comandos_de_voz", True))
        self.v_espacio = tk.BooleanVar(value=fo.get("espacio_final", True))
        ttk.Checkbutton(f, text='Quitar muletillas y repeticiones ("eh", "mmm", "que que")',
                        variable=self.v_muletillas).grid(row=9, column=0, columnspan=3, sticky="w")
        ttk.Checkbutton(f, text='Comandos de voz: "punto y aparte", "nueva línea"', variable=self.v_comandos).grid(
            row=10, column=0, columnspan=3, sticky="w", pady=(6, 0))
        ttk.Checkbutton(f, text="Añadir un espacio al final (para seguir dictando)", variable=self.v_espacio).grid(
            row=11, column=0, columnspan=3, sticky="w", pady=(6, 0))
        ttk.Label(f, text="Duración mínima").grid(row=12, column=0, sticky="w", padx=(0, 16), pady=(12, 0))
        df = ttk.Frame(f)
        df.grid(row=12, column=1, sticky="w", pady=(12, 0))
        self.v_min = tk.DoubleVar(value=float(self.cfg["audio"].get("duracion_minima_s", 0.35)))
        ttk.Spinbox(df, from_=0.1, to=2.0, increment=0.05, textvariable=self.v_min, width=6, format="%.2f").pack(
            side="left")
        ttk.Label(df, text="segundos  (pulsaciones más cortas se ignoran)", foreground="#8a8a8a").pack(
            side="left", padx=8)

    def _combo(self, f, fila, texto, lista, valor):
        ttk.Label(f, text=texto).grid(row=fila, column=0, sticky="w", padx=(0, 16), pady=4)
        v = tk.StringVar(value=_etiqueta(lista, valor))
        ttk.Combobox(f, textvariable=v, values=[e for e, _ in lista], state="readonly", width=40).grid(
            row=fila, column=1, columnspan=2, sticky="w", pady=4)
        return v

    # ─────────── Diccionario ───────────
    def _tab_diccionario(self, f):
        f.columnconfigure(0, weight=1)
        f.rowconfigure(1, weight=1)
        ttk.Label(f, text="Sin reemplazo: vocabulario (nombres que Whisper debe escribir así).  "
                          "Con reemplazo: snippet (dices la frase y se escribe el texto).",
                  foreground="#8a8a8a", wraplength=700, justify="left").grid(row=0, column=0, columnspan=2,
                                                                             sticky="w", pady=(0, 8))
        marco = ttk.Frame(f)
        marco.grid(row=1, column=0, columnspan=2, sticky="nsew")
        marco.columnconfigure(0, weight=1)
        marco.rowconfigure(0, weight=1)
        self.tree_dicc = ttk.Treeview(marco, columns=("frase", "reemplazo"), show="headings", selectmode="browse")
        self.tree_dicc.heading("frase", text="Frase")
        self.tree_dicc.heading("reemplazo", text="Se escribe como")
        self.tree_dicc.column("frase", width=220, anchor="w")
        self.tree_dicc.column("reemplazo", width=420, anchor="w")
        self.tree_dicc.grid(row=0, column=0, sticky="nsew")
        sb = ttk.Scrollbar(marco, orient="vertical", command=self.tree_dicc.yview)
        sb.grid(row=0, column=1, sticky="ns")
        self.tree_dicc.configure(yscrollcommand=sb.set)
        self.tree_dicc.bind("<<TreeviewSelect>>", self._dicc_seleccion)

        form = ttk.Frame(f, padding=(0, 10, 0, 0))
        form.grid(row=2, column=0, columnspan=2, sticky="ew")
        form.columnconfigure(1, weight=1)
        ttk.Label(form, text="Frase").grid(row=0, column=0, sticky="w", padx=(0, 10))
        self.v_frase = tk.StringVar()
        ttk.Entry(form, textvariable=self.v_frase).grid(row=0, column=1, sticky="ew")
        ttk.Label(form, text="Reemplazo").grid(row=1, column=0, sticky="nw", padx=(0, 10), pady=(8, 0))
        self.txt_reemplazo = tk.Text(form, height=3, wrap="word", font=("Segoe UI", 10), relief="flat",
                                     borderwidth=1, highlightthickness=1)
        self.txt_reemplazo.grid(row=1, column=1, sticky="ew", pady=(8, 0))
        botones = ttk.Frame(form, padding=(0, 10, 0, 0))
        botones.grid(row=2, column=0, columnspan=2, sticky="ew")
        ttk.Button(botones, text="Añadir", style="Accent.TButton", command=self._dicc_anadir).pack(side="left")
        ttk.Button(botones, text="Actualizar", command=self._dicc_actualizar).pack(side="left", padx=8)
        ttk.Button(botones, text="Eliminar", command=self._dicc_eliminar).pack(side="left")
        try:
            import importar_wispr

            if importar_wispr.hay_wispr():
                ttk.Button(botones, text="Importar de Wispr Flow", command=self._dicc_wispr).pack(side="right")
        except Exception:  # noqa: BLE001
            pass
        self._dicc_refrescar()

    def _dicc_refrescar(self, seleccionar: int | None = None):
        self.tree_dicc.delete(*self.tree_dicc.get_children())
        for i, e in enumerate(self.entradas):
            reemplazo = (e.get("reemplazo") or "").replace("\n", " ⏎ ")
            self.tree_dicc.insert("", "end", iid=str(i), values=(e["frase"], reemplazo or "—"))
        if seleccionar is not None and 0 <= seleccionar < len(self.entradas):
            self.tree_dicc.selection_set(str(seleccionar))
            self.tree_dicc.see(str(seleccionar))

    def _dicc_seleccion(self, _e=None):
        sel = self.tree_dicc.selection()
        if not sel:
            return
        e = self.entradas[int(sel[0])]
        self.v_frase.set(e["frase"])
        self.txt_reemplazo.delete("1.0", "end")
        self.txt_reemplazo.insert("1.0", e.get("reemplazo") or "")

    def _dicc_form(self):
        frase = self.v_frase.get().strip()
        reemplazo = self.txt_reemplazo.get("1.0", "end").rstrip("\n")
        return frase, (reemplazo if reemplazo.strip() else None)

    def _dicc_anadir(self):
        frase, reemplazo = self._dicc_form()
        if not frase:
            return
        if any(e["frase"].lower() == frase.lower() for e in self.entradas):
            messagebox.showinfo("YOW", f'"{frase}" ya está en el diccionario. Selecciónala y pulsa Actualizar.',
                                parent=self.win)
            return
        self.entradas.append({"frase": frase, "reemplazo": reemplazo})
        self._dicc_refrescar(len(self.entradas) - 1)
        self.v_frase.set("")
        self.txt_reemplazo.delete("1.0", "end")

    def _dicc_actualizar(self):
        sel = self.tree_dicc.selection()
        frase, reemplazo = self._dicc_form()
        if not sel or not frase:
            return
        i = int(sel[0])
        self.entradas[i] = {"frase": frase, "reemplazo": reemplazo}
        self._dicc_refrescar(i)

    def _dicc_eliminar(self):
        sel = self.tree_dicc.selection()
        if not sel:
            return
        del self.entradas[int(sel[0])]
        self._dicc_refrescar()
        self.v_frase.set("")
        self.txt_reemplazo.delete("1.0", "end")

    def _dicc_wispr(self):
        import importar_wispr

        try:
            filas = importar_wispr.leer_wispr()
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("YOW", f"No pude leer el diccionario de Wispr Flow:\n{e}", parent=self.win)
            return
        existentes = {e["frase"].lower() for e in self.entradas}
        nuevas = 0
        for frase, reemplazo in filas:
            if frase and frase.lower() not in existentes:
                self.entradas.append({"frase": frase, "reemplazo": reemplazo})
                existentes.add(frase.lower())
                nuevas += 1
        self._dicc_refrescar()
        messagebox.showinfo("YOW", f"Importadas {nuevas} entradas nuevas de Wispr Flow.\nPulsa Guardar para conservarlas.",
                            parent=self.win)

    # ─────────── IA local ───────────
    def _tab_ia(self, f):
        f.columnconfigure(1, weight=1)
        ll = self.cfg["llm"]
        self.v_llm = tk.BooleanVar(value=ll.get("activo", False))
        ttk.Checkbutton(f, text="Usar un modelo de IA local para pulir el texto", variable=self.v_llm,
                        style="Switch.TCheckbutton", command=self._ia_habilitar).grid(row=0, column=0, columnspan=3,
                                                                                      sticky="w")
        self._ayuda(f, 'Entiende autocorrecciones ("a las 3, no, a las 4" → "a las 4"), arma listas y activa el '
                       "modo comando. Funciona con Ollama o LM Studio en tu PC: nada sale de tu máquina.", 1, col=0)
        self.campos_ia = []
        ttk.Label(f, text="Servidor").grid(row=2, column=0, sticky="w", padx=(0, 16), pady=4)
        self.v_url = tk.StringVar(value=ll.get("url", "http://localhost:11434/v1"))
        e1 = ttk.Entry(f, textvariable=self.v_url, width=44)
        e1.grid(row=2, column=1, sticky="w", pady=4)
        ttk.Label(f, text="Modelo").grid(row=3, column=0, sticky="w", padx=(0, 16), pady=4)
        self.v_llm_modelo = tk.StringVar(value=ll.get("modelo", "qwen2.5:7b-instruct"))
        e2 = ttk.Entry(f, textvariable=self.v_llm_modelo, width=44)
        e2.grid(row=3, column=1, sticky="w", pady=4)
        ttk.Label(f, text="Estilo").grid(row=4, column=0, sticky="w", padx=(0, 16), pady=4)
        self.v_estilo = tk.StringVar(value=_etiqueta(ESTILOS, ll.get("estilo", "natural")))
        e3 = ttk.Combobox(f, textvariable=self.v_estilo, values=[e for e, _ in ESTILOS], state="readonly", width=20)
        e3.grid(row=4, column=1, sticky="w", pady=4)
        pf = ttk.Frame(f)
        pf.grid(row=5, column=1, sticky="w", pady=(10, 0))
        b = ttk.Button(pf, text="Probar conexión", command=self._ia_probar)
        b.pack(side="left")
        self.lbl_ia = ttk.Label(pf, text="")
        self.lbl_ia.pack(side="left", padx=10)
        self.campos_ia = [e1, e2, e3, b]

        self._seccion(f, "¿No tienes un servidor de IA?", 6)
        guia = ttk.Frame(f)
        guia.grid(row=7, column=0, columnspan=3, sticky="w")
        ttk.Label(guia, text="1. Instala Ollama:  winget install Ollama.Ollama\n"
                             "2. Descarga un modelo:  ollama pull qwen2.5:7b-instruct\n"
                             "3. Activa el interruptor de arriba y pulsa Probar conexión.\n\n"
                             "Con 4 GB de VRAM, un modelo de 3B–7B cuantizado convive bien con Whisper.",
                  justify="left", font=("Consolas", 10)).pack(anchor="w")
        ttk.Button(guia, text="Abrir ollama.com", command=lambda: webbrowser.open("https://ollama.com")).pack(
            anchor="w", pady=(10, 0))
        self._ia_habilitar()

    def _ia_habilitar(self):
        estado = "normal" if self.v_llm.get() else "disabled"
        for w in self.campos_ia:
            w.configure(state="readonly" if (estado == "normal" and isinstance(w, ttk.Combobox)) else estado)

    def _ia_probar(self):
        self.lbl_ia.configure(text="Probando…", foreground="#888888")
        llm = type(self.app.llm)({"llm": {"activo": True, "url": self.v_url.get().strip(), "modelo": self.v_llm_modelo.get().strip(),
                           "timeout_s": 30}})

        def probar():
            try:
                r = llm._chat("Responde solo con la palabra OK.", "ping")
                msg, color = f"Conectado ✓  (respondió: {r[:30]})", "#2e9e4f"
            except Exception as e:  # noqa: BLE001
                msg, color = f"Sin conexión: {str(e)[:60]}", "#d13438"
            self.app.en_ui(lambda: self.lbl_ia.configure(text=msg, foreground=color))

        threading.Thread(target=probar, daemon=True).start()

    # ─────────── Historial ───────────
    def _tab_historial(self, f):
        f.columnconfigure(0, weight=1)
        f.rowconfigure(1, weight=1)
        arriba = ttk.Frame(f)
        arriba.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        arriba.columnconfigure(1, weight=1)
        ttk.Label(arriba, text="Buscar").grid(row=0, column=0, padx=(0, 10))
        self.v_buscar = tk.StringVar()
        e = ttk.Entry(arriba, textvariable=self.v_buscar)
        e.grid(row=0, column=1, sticky="ew")
        self.v_buscar.trace_add("write", lambda *_: self._cargar_historial())

        marco = ttk.Frame(f)
        marco.grid(row=1, column=0, sticky="nsew")
        marco.columnconfigure(0, weight=1)
        marco.rowconfigure(0, weight=1)
        self.tree_hist = ttk.Treeview(marco, columns=("ts", "app", "texto"), show="headings", selectmode="extended")
        for col, txt, ancho in [("ts", "Fecha", 140), ("app", "App", 110), ("texto", "Texto", 460)]:
            self.tree_hist.heading(col, text=txt)
            self.tree_hist.column(col, width=ancho, anchor="w", stretch=(col == "texto"))
        self.tree_hist.grid(row=0, column=0, sticky="nsew")
        sb = ttk.Scrollbar(marco, orient="vertical", command=self.tree_hist.yview)
        sb.grid(row=0, column=1, sticky="ns")
        self.tree_hist.configure(yscrollcommand=sb.set)
        self.tree_hist.bind("<Double-1>", lambda _e: self._hist_copiar())

        abajo = ttk.Frame(f, padding=(0, 10, 0, 0))
        abajo.grid(row=2, column=0, sticky="ew")
        ttk.Button(abajo, text="Copiar", style="Accent.TButton", command=self._hist_copiar).pack(side="left")
        self.lbl_hist = ttk.Label(abajo, text="", foreground="#888888")
        self.lbl_hist.pack(side="left", padx=10)
        ttk.Button(abajo, text="Borrar historial…", command=self._hist_borrar).pack(side="right")
        self._textos: dict[str, str] = {}
        self._cargar_historial()

    def _cargar_historial(self):
        self.tree_hist.delete(*self.tree_hist.get_children())
        self._textos = {}
        if not DB_PATH.exists():
            self.lbl_hist.configure(text="Todavía no has dictado nada.")
            return
        q = f"%{self.v_buscar.get().strip()}%"
        try:
            db = sqlite3.connect(DB_PATH)
            filas = db.execute("SELECT id, ts, app, texto_final FROM historial WHERE texto_final LIKE ? "
                               "ORDER BY id DESC LIMIT 500", (q,)).fetchall()
            total = db.execute("SELECT COUNT(*), COALESCE(SUM(palabras), 0) FROM historial").fetchone()
            db.close()
        except sqlite3.Error as e:
            self.lbl_hist.configure(text=f"No pude leer el historial: {e}")
            return
        for i, ts, app, texto in filas:
            self._textos[str(i)] = texto or ""
            self.tree_hist.insert("", "end", iid=str(i), values=(ts, app or "", (texto or "").replace("\n", " ⏎ ")))
        self.lbl_hist.configure(text=f"{total[0]} dictados · {total[1]:,} palabras".replace(",", "."))

    def _hist_copiar(self):
        sel = self.tree_hist.selection()
        if not sel:
            return
        texto = "\n".join(self._textos.get(i, "") for i in sel)
        self.win.clipboard_clear()
        self.win.clipboard_append(texto)
        self.lbl_hist.configure(text="Copiado al portapapeles ✓")

    def _hist_borrar(self):
        if not DB_PATH.exists():
            return
        if not messagebox.askyesno("YOW", "¿Borrar todo el historial de dictados?\nNo se puede deshacer.",
                                   icon="warning", parent=self.win):
            return
        db = sqlite3.connect(DB_PATH)
        db.execute("DELETE FROM historial")
        db.commit()
        db.execute("VACUUM")
        db.close()
        self._cargar_historial()

    # ─────────── Acerca de ───────────
    def _tab_acerca(self, f):
        VERSION = getattr(self.app, "version", "")
        f.columnconfigure(0, weight=1)
        try:
            from PIL import Image, ImageTk

            img = Image.open(ICONO_PNG).resize((96, 96), Image.LANCZOS)
            self._img = ImageTk.PhotoImage(img, master=self.win)
            ttk.Label(f, image=self._img).grid(row=0, column=0, pady=(20, 10))
        except Exception:  # noqa: BLE001
            pass
        ttk.Label(f, text="YOW", font=("Segoe UI Semibold", 22)).grid(row=1, column=0)
        ttk.Label(f, text="Your Own Whisper", font=("Segoe UI", 12), foreground="#8a8a8a").grid(row=2, column=0)
        ttk.Label(f, text=f"Versión {VERSION}", foreground="#8a8a8a").grid(row=3, column=0, pady=(6, 0))
        ttk.Label(f, text="Dictado por voz 100 % local. Tu audio nunca sale de tu PC.", wraplength=480,
                  justify="center").grid(row=4, column=0, pady=(16, 0))
        b = ttk.Frame(f)
        b.grid(row=5, column=0, pady=(24, 0))
        ttk.Button(b, text="Proyecto en GitHub", command=lambda: webbrowser.open(URL_REPO)).pack(side="left", padx=4)
        ttk.Button(b, text="Carpeta de datos", command=lambda: os.startfile(RAIZ)).pack(side="left", padx=4)
        ttk.Button(b, text="Ver registro", command=lambda: os.startfile(LOG_PATH) if LOG_PATH.exists() else None).pack(
            side="left", padx=4)
        ttk.Label(f, text="Licencia MIT · Whisper (OpenAI) vía faster-whisper", foreground="#8a8a8a").grid(
            row=6, column=0, pady=(24, 0))

    # ─────────── guardar ───────────
    def guardar(self):
        a = {clave: getattr(self.v_atajos[clave], "crudo", "") for clave, _, _ in ATAJOS}
        if any(not v for v in a.values()):
            messagebox.showerror("YOW", "Todos los atajos necesitan una combinación.", parent=self.win)
            return
        base = set(a["mantener_para_dictar"].split("+"))
        for clave, nombre in [("manos_libres", "Manos libres"), ("modo_comando", "Modo comando")]:
            extra = set(a[clave].split("+"))
            if not (base < extra):
                messagebox.showerror(
                    "YOW", f"El atajo de «{nombre}» debe ser el de dictar más una tecla.\n"
                           f"Por ejemplo: {_mostrar_atajo(a['mantener_para_dictar'])} + Espacio.", parent=self.win)
                self.nb.select(self.pestanas["general"])
                return

        cfg = copy.deepcopy(self.cfg)
        cfg["atajos"].update(a)
        cfg["audio"].update(sonidos=self.v_sonidos.get(), dispositivo_mic=_valor(self.mics, self.v_mic.get()),
                            duracion_minima_s=round(float(self.v_min.get()), 2))
        cfg["pegado"]["restaurar_portapapeles"] = self.v_portapapeles.get()
        cfg["whisper"].update(idioma=_valor(IDIOMAS, self.v_idioma.get()), dispositivo=_valor(DISPOSITIVOS, self.v_disp.get()),
                              modelo=_valor(MODELOS_GPU, self.v_mod_gpu.get()),
                              modelo_cpu=_valor(MODELOS_CPU, self.v_mod_cpu.get()),
                              beam_size=int(self.v_beam.get()), vad=self.v_vad.get())
        cfg["formato"].update(quitar_muletillas=self.v_muletillas.get(), comandos_de_voz=self.v_comandos.get(),
                              espacio_final=self.v_espacio.get())
        cfg["llm"].update(activo=self.v_llm.get(), url=self.v_url.get().strip(),
                          modelo=self.v_llm_modelo.get().strip(), estilo=_valor(ESTILOS, self.v_estilo.get()))

        try:
            CONFIG_PATH.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
            DICC_PATH.write_text(json.dumps({"entradas": self.entradas}, ensure_ascii=False, indent=2),
                                 encoding="utf-8")
        except OSError as e:
            messagebox.showerror("YOW", f"No pude guardar los ajustes:\n{e}", parent=self.win)
            return
        if self.v_inicio.get() != self._inicio_antes:
            try:
                _poner_inicio(self.v_inicio.get())
                self._inicio_antes = self.v_inicio.get()
            except Exception as e:  # noqa: BLE001
                messagebox.showwarning("YOW", f"No pude cambiar el inicio con Windows:\n{e}", parent=self.win)

        viejo = self.app.cfg.get("whisper", {})
        reinicio = any(viejo.get(k) != cfg["whisper"][k] for k in ("modelo", "modelo_cpu", "dispositivo"))
        self.app.recargar()
        self.cfg = copy.deepcopy(cfg)
        if reinicio:
            if messagebox.askyesno("YOW", "Los cambios de modelo se aplican al reiniciar YOW.\n¿Reiniciar ahora?",
                                   parent=self.win):
                self.win.destroy()
                self.app.reiniciar()
                return
        self.lbl_estado.configure(text="Ajustes guardados ✓")
        self.win.after(2500, lambda: self.lbl_estado.winfo_exists() and self.lbl_estado.configure(
            text=self._texto_estado()))

    def cerrar(self):
        if self.app.captura is not None:
            self.app.captura = None
        self.win.destroy()
        VentanaAjustes._actual = None
