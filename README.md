<p align="center">
  <img src="assets/yow.png" width="128" alt="YOW">
</p>

<h1 align="center">YOW · Your Own Whisper</h1>

<p align="center">
  Dictado por voz para Windows que funciona <b>100 % en tu PC</b>: sin nube, sin cuenta, sin límite de palabras.<br>
  <i>Local, private voice dictation for Windows: hold a hotkey, speak, release — your words appear in any app.</i>
</p>

---

Mantén **`Ctrl + Win`**, habla y suelta: YOW transcribe tu voz con [Whisper](https://github.com/SYSTRAN/faster-whisper) en tu propia máquina, limpia el texto y lo pega en la app que tengas enfocada (navegador, editor de código, Slack, Word…). Inspirado en apps de dictado con IA como Wispr Flow, pero tu audio nunca sale de tu computadora.

## Funciones

- **Mantener para dictar** (`Ctrl+Win`) y **manos libres** (`Ctrl+Win+Espacio`, se detiene con `Ctrl+Win`). `Esc` cancela.
- **Whisper `large-v3-turbo` en GPU NVIDIA** (~2 s para 9 s de audio en una GTX 1650), o un modelo más pequeño en CPU si no tienes GPU.
- **Limpieza automática:** quita muletillas ("eh", "mmm") y palabras repetidas, y entiende comandos de voz como "punto y aparte" o "nueva línea".
- **Diccionario y snippets:** escribe bien tus nombres propios y expande atajos ("mi firma" → tu firma completa).
- **LLM local opcional** (Ollama / LM Studio): limpieza más inteligente ("a las 3, no, a las 4" → "a las 4"), listas, y **modo comando** (`Ctrl+Win+Alt`) para reescribir con la voz el texto seleccionado.
- **Pegar la última transcripción** con `Shift+Alt+Z`, e **historial local** en SQLite.
- **Barra flotante** con el nivel del micrófono, sonidos, icono en la bandeja e inicio con Windows.
- **Importa tu diccionario de Wispr Flow** si lo tienes instalado.

## Instalación

1. Descarga **`YOW-Setup-x.y.z.exe`** desde [Releases](https://github.com/JMRR45/yow/releases/latest) y ejecútalo (no necesita permisos de administrador).
2. El instalador prepara todo en una ventana: Python 3.12 (si no lo tienes, te ofrece instalarlo con winget), las dependencias, las librerías CUDA si hay GPU NVIDIA y el modelo de Whisper (~1,6 GB en GPU, ~0,5 GB en CPU). La primera vez puede tardar varios minutos.
3. Abre **YOW** desde el menú Inicio. Cuando la barra inferior diga *Listo*, mantén `Ctrl+Win` y habla.

**Requisitos:** Windows 10/11 de 64 bits, micrófono, ~4 GB libres. GPU NVIDIA opcional, pero recomendada.

Si algo falla durante la instalación, usa **"Reparar YOW"** en el menú Inicio. Para desinstalar, ve a *Configuración → Aplicaciones*; te preguntará si también quieres borrar tus datos.

## Configuración

Desde el icono de la bandeja → *Editar configuración* (`%LOCALAPPDATA%\YOW\config.json`):

| Clave | Qué hace |
|---|---|
| `atajos.*` | Combinaciones con `+`: `ctrl`, `alt`, `shift`, `win`, `space`, letras… |
| `whisper.idioma` | `"es"`, `"en"`… o `"auto"` |
| `whisper.dispositivo` | `"auto"`, `"cuda"` o `"cpu"` |
| `whisper.modelo` / `modelo_cpu` | `large-v3-turbo`, `medium`, `small`, `base`… |
| `formato.*` | Quitar muletillas, comandos de voz, espacio al final |
| `llm.*` | Limpieza con IA y modo comando (ver abajo) |
| `audio.sonidos`, `audio.dispositivo_mic` | Sonidos y micrófono a usar |

Después de editar, usa *Recargar* en la bandeja. Los atajos y el modelo necesitan reiniciar YOW.

### LLM local (opcional)

Funciona con cualquier servidor compatible con la API de OpenAI:

```powershell
winget install Ollama.Ollama
ollama pull qwen2.5:7b-instruct
```

En `config.json`, pon `"llm": { "activo": true, "url": "http://localhost:11434/v1", "modelo": "qwen2.5:7b-instruct" }`. Para LM Studio, usa `http://localhost:1234/v1`. Con 4 GB de VRAM, un modelo de 3B–7B cuantizado convive bien con Whisper.

## Diccionario

En la bandeja → *Editar diccionario* (`%LOCALAPPDATA%\YOW\diccionario.json`):

```json
{ "entradas": [
  { "frase": "GitHub", "reemplazo": null },
  { "frase": "mi firma", "reemplazo": "Saludos,\nTu Nombre" }
] }
```

- **Sin `reemplazo`:** vocabulario. Whisper lo recibe como pista y YOW fuerza esa forma de escribirlo.
- **Con `reemplazo`:** snippet. La frase dicha se sustituye por el texto.

## Desarrollo

```powershell
git clone https://github.com/JMRR45/yow; cd yow
New-Item portable    # modo portable: config, diccionario y modelos se guardan en esta carpeta
powershell -ExecutionPolicy Bypass -File instalador\configurar.ps1 -App .
.\iniciar.bat
```

Otros comandos:

- `.venv\Scripts\python.exe yow.py --probar audio.wav`: transcribe un archivo, sin atajos ni pegado.
- `.venv\Scripts\python.exe yow.py --historial 30`: muestra tus últimas transcripciones.
- `.venv\Scripts\python.exe assets\crear_icono.py`: regenera el icono.
- `powershell -File instalador\compilar.ps1`: genera `dist\YOW-Setup-x.y.z.exe` (requiere [Inno Setup 6](https://jrsoftware.org/isinfo.php)).

| Archivo | Para qué |
|---|---|
| `yow.py` | La app: atajos, grabación, Whisper, formato, LLM, pegado, barra y bandeja |
| `rutas.py` | Modo portable (junto al código) o instalado (`%LOCALAPPDATA%\YOW`) |
| `importar_wispr.py` | Importa el diccionario de Wispr Flow (solo lectura) |
| `instalador/` | Script de Inno Setup, configuración de dependencias y compilación |

## Limitaciones

- Al restaurar el portapapeles solo se conserva texto: si tenías copiada una imagen, se pierde.
- Las apps que corren como administrador no reciben el pegado, salvo que YOW también corra como administrador.
- Solo Windows.

## Licencia

[MIT](LICENSE)
