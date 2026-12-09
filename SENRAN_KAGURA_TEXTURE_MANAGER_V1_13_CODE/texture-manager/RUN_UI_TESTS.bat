@echo off
cd /d "%~dp0"
py -3 TEST_STARTUP_LANGUAGE.py
if errorlevel 1 goto fim
py -3 TESTAR_CATALOGO.py --gui
if errorlevel 1 goto fim
py -3 TESTAR_MODLOAD.py --gui
if errorlevel 1 goto fim
py -3 TESTAR_HD_CACHE.py --gui
if errorlevel 1 goto fim
py -3 TESTAR_SELETIVO.py --gui
if errorlevel 1 goto fim
py -3 TESTAR_ARRASTAR.py
if errorlevel 1 goto fim
py -3 TESTAR_IDIOMA.py
if errorlevel 1 goto fim
py -3 TESTAR_EXTRACAO.py
if errorlevel 1 goto fim
py -3 TESTAR_SUBSTITUIR_ALVO.py
if errorlevel 1 goto fim
py -3 TESTAR_REVISAO.py
if errorlevel 1 goto fim
py -3 TESTAR_TROCA_ORIGEM.py
if errorlevel 1 goto fim
py -3 TESTAR_ADAPTACAO_DIRETA.py
if errorlevel 1 goto fim
py -3 TESTAR_CAMINHOS.py --gui
if errorlevel 1 goto fim
py -3 TESTAR_ARQUIVOS_MODIFICADOS.py --gui
if errorlevel 1 goto fim
py -3 TESTAR_VER_MOD.py
if errorlevel 1 goto fim
:fim
pause
