@echo off
setlocal
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Instalar_SMAA.ps1"
if errorlevel 1 echo SMAA nao instalado. Verifique a conexao e o erro acima.
pause
endlocal
