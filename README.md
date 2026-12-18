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

1. Descarga **`YOW-Setup-x.y.z.exe`** (~530 MB) desde [Releases](https://github.com/JMRR45/yow/releases/latest) y ejecútalo. No necesita permisos de administrador.
2. El instalador trae YOW ya compilado, con las librerías CUDA incluidas: no instala Python ni ejecuta scripts. Durante la instalación descarga el modelo de Whisper con barra de progreso y verificación SHA-256: el de GPU (1,6 GB) si detecta una tarjeta NVIDIA, o el de CPU (480 MB) si no.
3. Abre **YOW** desde el menú Inicio. Cuando la barra inferior diga *Listo*, mantén `Ctrl+Win` y habla.

**Requisitos:** Windows 10/11 de 64 bits, micrófono, ~3 GB libres. GPU NVIDIA opcional (con driver actualizado), pero recomendada.

> Windows SmartScreen puede avisar porque el instalador no está firmado: *Más información → Ejecutar de todas formas*.

Para desinstalar, ve a *Configuración → Aplicaciones → YOW*. Te preguntará si también quieres borrar tus datos.

## Ajustes

Haz **clic en el icono de YOW en la bandeja** (o vuelve a abrir YOW desde el menú Inicio) para abrir la ventana de ajustes:

| Pestaña | Qué puedes cambiar |
|---|---|
| **General** | Atajos (pulsa *Cambiar* y presiona la combinación), micrófono, sonidos, inicio con Windows |
| **Dictado** | Idioma, GPU o CPU, modelo de Whisper, precisión, filtro de silencios y formato del texto |
| **Diccionario** | Vocabulario y snippets; importar desde Wispr Flow |
| **IA local** | Activar Ollama / LM Studio, probar la conexión y elegir el estilo |
| **Historial** | Buscar y copiar todo lo que has dictado |

Los cambios se aplican al guardar. Solo cambiar de modelo o de dispositivo reinicia YOW (te lo pregunta). Los ajustes se guardan en `%LOCALAPPDATA%\YOW\config.json`.

### LLM local (opcional)

Funciona con cualquier servidor compatible con la API de OpenAI:

```powershell
winget install Ollama.Ollama
ollama pull qwen2.5:7b-instruct
```

Luego, en *Ajustes → IA local*, activa el interruptor y pulsa *Probar conexión*. Para LM Studio, usa el servidor `http://localhost:1234/v1`. Con 4 GB de VRAM, un modelo de 3B–7B cuantizado convive bien con Whisper.

## Diccionario

En *Ajustes → Diccionario* (o *Diccionario* en el menú de la bandeja):

- **Sin reemplazo:** vocabulario, por ejemplo "GitHub". Whisper lo recibe como pista y YOW fuerza esa forma de escribirlo.
- **Con reemplazo:** snippet, por ejemplo "mi firma" → "Saludos, Tu Nombre". La frase dicha se sustituye por el texto.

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

### Compilar el instalador

```powershell
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
winget install JRSoftware.InnoSetup
powershell -ExecutionPolicy Bypass -File instalador\compilar.ps1   # → dist\YOW-Setup-x.y.z.exe
```

`compilar.ps1` congela la app con PyInstaller (`build\dist\YOW\YOW.exe`). Solo incluye las 3 DLLs de CUDA que CTranslate2 carga de verdad (`cublas64_12`, `cublasLt64_12`, `cudnn64_9`) y luego empaqueta todo con Inno Setup.

| Archivo | Para qué |
|---|---|
| `yow.py` | La app: atajos, grabación, Whisper, formato, LLM, pegado, barra y bandeja |
| `ajustes.py` | Ventana de ajustes (tkinter + tema Sun Valley) |
| `rutas.py` | Modo portable (junto al programa) o instalado (`%LOCALAPPDATA%\YOW`) |
| `importar_wispr.py` | Importa el diccionario de Wispr Flow (solo lectura) |
| `instalador/yow.spec` | Compilación con PyInstaller |
| `instalador/yow.iss` | Instalador de Inno Setup (descarga del modelo, accesos directos, desinstalador) |
| `instalador/configurar.ps1` | Prepara el entorno de desarrollo (venv, dependencias, CUDA, modelo) |

## Limitaciones

- Al restaurar el portapapeles solo se conserva texto: si tenías copiada una imagen, se pierde.
- Las apps que corren como administrador no reciben el pegado, salvo que YOW también corra como administrador.
- Solo Windows.

## Licencia

[MIT](LICENSE)
