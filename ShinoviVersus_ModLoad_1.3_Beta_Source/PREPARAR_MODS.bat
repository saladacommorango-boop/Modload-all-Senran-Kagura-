@echo off
setlocal
cd /d "%~dp0"
if not exist "SKShinoviVersus.exe" (
  echo Coloque este BAT na pasta do jogo.
  pause
  exit /b 1
)
if not exist "modload\shinovi_prepare.exe" (
  echo Preparador nao encontrado.
  pause
  exit /b 1
)
echo Execute apenas com o jogo fechado.
start "" /wait "modload\shinovi_prepare.exe" "%CD%"
set "rc=%ERRORLEVEL%"
if exist "modload\preparacao_sv_v001.log" type "modload\preparacao_sv_v001.log"
echo.
echo Codigo de saida: %rc%
pause
exit /b %rc%
