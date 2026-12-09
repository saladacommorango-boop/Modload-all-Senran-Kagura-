@echo off
setlocal
cd /d "%~dp0"
if not exist "SKShinoviVersus.exe" goto wrong
if not exist "modload\shinovi_prepare.exe" goto wrong
echo Feche o jogo antes de continuar.
echo 1 - Testar somente a traducao completa 1.2
echo 2 - Testar somente a traducao sem texturas 1.2
echo 3 - Voltar ao modo normal (todos os mods)
choice /c 123 /n /m "Escolha: "
if errorlevel 3 goto normal
if errorlevel 2 goto sem
set "SEL=SHINOVI_VERSUS_PTBR_MODLOAD_V1.2_COMPLETO.zip"
goto isolate
:sem
set "SEL=SHINOVI_VERSUS_PTBR_MODLOAD_V1.2_SEM_TEXTURAS.zip"
:isolate
if not exist "modload\%SEL%" (
 echo ZIP nao encontrado: %SEL%
 echo Coloque o ZIP final na pasta modload com o nome original.
 pause
 exit /b 1
)
>"modload\SOMENTE_TRADUCAO_SV.txt" echo %SEL%
goto prepare
:normal
if exist "modload\SOMENTE_TRADUCAO_SV.txt" del /q "modload\SOMENTE_TRADUCAO_SV.txt"
:prepare
start "" /wait "modload\shinovi_prepare.exe" "%CD%"
set "RC=%ERRORLEVEL%"
if exist "modload\preparacao_sv_v001.log" type "modload\preparacao_sv_v001.log"
echo.
echo Codigo de saida: %RC%
if "%RC%"=="0" echo Se TOTAL mostrar 58 ou 15 no teste, abra o jogo normalmente.
if not "%RC%"=="0" echo Execute COLETAR_LOGS.bat e envie o relatorio.
pause
exit /b %RC%
:wrong
echo Extraia o ModLoad na pasta que contem SKShinoviVersus.exe.
pause
exit /b 1
