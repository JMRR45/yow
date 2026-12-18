"""Escribir texto tecla por tecla (para juegos y programas que no aceptan Ctrl+V).

Muchos juegos (DirectInput / Raw Input) leen el teclado físico y no usan el portapapeles, así que pegar no
funciona en su chat. Aquí simulamos las pulsaciones con SendInput usando *scancodes* de la distribución de
teclado activa, que es lo que esos juegos leen. Las tildes se escriben como en un teclado real (tecla muerta
´ + vocal) y, si un carácter no existe en la distribución, se manda como carácter Unicode.
"""

from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import time
import unicodedata

user32 = ctypes.windll.user32

KEYEVENTF_EXTENDEDKEY = 0x0001
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_UNICODE = 0x0004
KEYEVENTF_SCANCODE = 0x0008
SC_SHIFT, SC_CTRL, SC_ALT = 0x2A, 0x1D, 0x38

# marca combinante → carácter de la tecla muerta que la produce
MUERTAS = {"\u0301": "´", "\u0300": "`", "\u0308": "¨", "\u0302": "^", "\u0303": "~"}


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", wt.WORD), ("wScan", wt.WORD), ("dwFlags", wt.DWORD), ("time", wt.DWORD),
                ("dwExtraInfo", ctypes.c_size_t)]


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [("dx", wt.LONG), ("dy", wt.LONG), ("mouseData", wt.DWORD), ("dwFlags", wt.DWORD),
                ("time", wt.DWORD), ("dwExtraInfo", ctypes.c_size_t)]


class _U(ctypes.Union):
    _fields_ = [("ki", KEYBDINPUT), ("mi", MOUSEINPUT)]


class INPUT(ctypes.Structure):
    _fields_ = [("type", wt.DWORD), ("u", _U)]


user32.SendInput.argtypes = [wt.UINT, ctypes.POINTER(INPUT), ctypes.c_int]
user32.VkKeyScanExW.restype = ctypes.c_short
user32.GetKeyboardLayout.restype = ctypes.c_void_p
user32.VkKeyScanExW.argtypes = [wt.WCHAR, ctypes.c_void_p]
user32.MapVirtualKeyExW.argtypes = [wt.UINT, wt.UINT, ctypes.c_void_p]


def _enviar(eventos: list[tuple[int, int]], pausa: float):
    """eventos: (scan o código unicode, flags). Se mandan uno a uno con pausa: los juegos leen por fotograma."""
    for scan, flags in eventos:
        inp = INPUT(type=1)
        inp.u.ki = KEYBDINPUT(0, scan, flags, 0, 0)
        user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))
        time.sleep(pausa)


def _layout():
    hwnd = user32.GetForegroundWindow()
    hilo = user32.GetWindowThreadProcessId(hwnd, None)
    return user32.GetKeyboardLayout(hilo)


def _combo_tecla(ch: str, hkl) -> list[tuple[int, int]] | None:
    """Pulsaciones (con Shift/AltGr si hace falta) para un carácter que existe en la distribución."""
    if ord(ch) > 0xFFFF:  # emoji y otros fuera del plano básico: ninguna tecla los produce
        return None
    r = user32.VkKeyScanExW(ch, hkl)
    if r == -1:
        return None
    vk, estado = r & 0xFF, (r >> 8) & 0xFF
    if estado & ~0x07:  # Kana u otros modificadores raros
        return None
    scan = user32.MapVirtualKeyExW(vk, 0, hkl)  # MAPVK_VK_TO_VSC
    if not scan:
        return None
    mods = []
    if estado & 0x02 and estado & 0x04:  # AltGr = Ctrl + Alt derecha (+ Shift para mayúsculas como Ñ)
        mods = [(SC_SHIFT, 0)] if estado & 0x01 else []
        mods += [(SC_CTRL, 0), (SC_ALT, KEYEVENTF_EXTENDEDKEY)]
    else:
        if estado & 0x01:
            mods.append((SC_SHIFT, 0))
        if estado & 0x02:
            mods.append((SC_CTRL, 0))
        if estado & 0x04:
            mods.append((SC_ALT, 0))
    s = KEYEVENTF_SCANCODE
    abajo = [(sc, s | ext) for sc, ext in mods] + [(scan, s)]
    arriba = [(scan, s | KEYEVENTF_KEYUP)] + [(sc, s | ext | KEYEVENTF_KEYUP) for sc, ext in reversed(mods)]
    return abajo + arriba


def _unicode(ch: str) -> list[tuple[int, int]]:
    ev = []
    datos = ch.encode("utf-16-le")  # emoji → par sustituto (dos unidades)
    for i in range(0, len(datos), 2):
        cu = int.from_bytes(datos[i:i + 2], "little")
        ev += [(cu, KEYEVENTF_UNICODE), (cu, KEYEVENTF_UNICODE | KEYEVENTF_KEYUP)]
    return ev


def eventos_para(texto: str, hkl=None) -> list[tuple[int, int]]:
    hkl = hkl if hkl is not None else _layout()
    ev: list[tuple[int, int]] = []
    for ch in texto:
        if ch in "\r":
            continue
        if ch in "\n\t":
            ch = " "  # en el chat de un juego, Enter envía el mensaje: mejor un espacio
        combo = _combo_tecla(ch, hkl)
        if combo is None:
            base, *marcas = unicodedata.normalize("NFD", ch)
            if len(marcas) == 1 and marcas[0] in MUERTAS:
                muerta = _combo_tecla(MUERTAS[marcas[0]], hkl)
                letra = _combo_tecla(base, hkl)
                if muerta and letra:
                    combo = muerta + letra
        ev += combo if combo is not None else _unicode(ch)
    return ev


def escribir(texto: str, pausa: float = 0.006):
    _enviar(eventos_para(texto), pausa)


# ─────────────────────────── ¿pegar o escribir? ───────────────────────────

class RECT(ctypes.Structure):
    _fields_ = [("left", wt.LONG), ("top", wt.LONG), ("right", wt.LONG), ("bottom", wt.LONG)]


class MONITORINFO(ctypes.Structure):
    _fields_ = [("cbSize", wt.DWORD), ("rcMonitor", RECT), ("rcWork", RECT), ("dwFlags", wt.DWORD)]


user32.MonitorFromWindow.restype = ctypes.c_void_p
user32.MonitorFromWindow.argtypes = [wt.HWND, wt.DWORD]
user32.GetMonitorInfoW.argtypes = [ctypes.c_void_p, ctypes.POINTER(MONITORINFO)]

CLASES_ESCRITORIO = {"Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd"}


def pantalla_completa() -> bool:
    """La ventana activa ocupa todo su monitor (juego en pantalla completa o sin bordes)."""
    hwnd = user32.GetForegroundWindow()
    if not hwnd:
        return False
    clase = ctypes.create_unicode_buffer(256)
    user32.GetClassNameW(hwnd, clase, 256)
    if clase.value in CLASES_ESCRITORIO:
        return False
    r = RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(r))
    mi = MONITORINFO(cbSize=ctypes.sizeof(MONITORINFO))
    if not user32.GetMonitorInfoW(user32.MonitorFromWindow(hwnd, 2), ctypes.byref(mi)):
        return False
    m = mi.rcMonitor
    return r.left <= m.left and r.top <= m.top and r.right >= m.right and r.bottom >= m.bottom


def metodo_para(app: str, cfg: dict) -> str:
    """'pegar' o 'escribir' según la configuración y el programa activo."""
    p = cfg.get("pegado", {})
    metodo = p.get("metodo", "auto")
    if metodo in ("pegar", "escribir"):
        return metodo
    lista = {a.strip().lower().removesuffix(".exe") for a in p.get("escribir_en", []) if a.strip()}
    if app and app.lower() in lista:
        return "escribir"
    return "escribir" if pantalla_completa() else "pegar"
