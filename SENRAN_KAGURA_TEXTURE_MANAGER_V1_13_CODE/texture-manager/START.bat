@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
where py >nul 2>&1
if not errorlevel 1 (py -3 ADAPTADOR.py) else (python ADAPTADOR.py)
if errorlevel 1 (
 echo Install Python 3.10+ with Tkinter and run INSTALL_DEPENDENCIES.bat.
 pause
)
