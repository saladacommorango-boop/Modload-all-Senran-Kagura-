@echo off
cd /d "%~dp0"
py -3 GERENCIADOR_TEXTOS.py
if errorlevel 1 pause
