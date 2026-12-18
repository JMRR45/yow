@echo off
rem Modo portable / desarrollo: inicia YOW desde esta carpeta sin consola (logs en datos\yow.log)
cd /d "%~dp0"
if not exist config.json if not exist portable type nul > portable
start "" ".venv\Scripts\pythonw.exe" yow.py
