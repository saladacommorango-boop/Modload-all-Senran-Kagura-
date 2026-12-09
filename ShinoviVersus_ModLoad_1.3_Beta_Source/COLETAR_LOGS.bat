@echo off
setlocal
cd /d "%~dp0"
(
 echo === Shinovi Versus ModLoad V1.3 - Diagnostico ===
 echo Data: %DATE% %TIME%
 echo Raiz: %CD%
 echo === Conteudo da pasta modload ===
 dir /b "modload\*" 2^>nul
 echo === Modo selecionado ===
 if exist "modload\SOMENTE_TRADUCAO_SV.txt" type "modload\SOMENTE_TRADUCAO_SV.txt"
 echo === Cache ===
 if exist "modload\cache_sv_v001\READY" (echo READY presente) else (echo READY ausente)
 echo === Preparador ===
 if exist "modload\preparacao_sv_v001.log" (type "modload\preparacao_sv_v001.log") else (echo Log ausente)
 echo === Runtime DLL ===
 if exist "modload\runtime_sv_v002.log" (type "modload\runtime_sv_v002.log") else (echo Log ausente)
)>"DIAGNOSTICO_SV.txt"
echo Relatorio local: DIAGNOSTICO_SV.txt.
echo Revise caminhos pessoais e nomes de mods antes de compartilhar.
echo Review personal paths and mod names before sharing.
echo Nenhum arquivo do jogo foi alterado.
pause
