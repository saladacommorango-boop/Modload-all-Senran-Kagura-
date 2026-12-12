@echo off
cd /d "%~dp0"
where py >nul 2>&1
if errorlevel 1 (
  python GERENCIADOR_TEXTOS.py
) else (
  py -3 GERENCIADOR_TEXTOS.py
)
if errorlevel 1 pause
