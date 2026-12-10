@echo off
setlocal
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Salvar_Teste.ps1"
if errorlevel 1 echo Falha ao salvar / Failed to save test.
pause
endlocal
