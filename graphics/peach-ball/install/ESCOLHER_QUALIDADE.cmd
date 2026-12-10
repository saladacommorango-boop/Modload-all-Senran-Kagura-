@echo off
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || goto :fail_nopop
if not exist "SKPeachBall.exe" goto :wrong_folder
if not exist "d3d11.dll" goto :wrong_folder
cls
echo GKARIEL GRAPHICS V028 RC1 - PEACH BALL
echo Feche o jogo antes de continuar. / Close the game before continuing.
echo.
echo 1 - Muito leve / Very light: FXAA only
echo 2 - Leve / Light: MSAA 2x (default)
echo 3 - Equilibrado / Balanced: MSAA 4x + clarity 10
echo 4 - Qualidade / Quality: MSAA 8x + clarity 15
echo 5 - Maximo / Maximum EXPERIMENTAL: 8x + SMAA Ultra + AF + A2C
echo 6 - Sombras HD EXPERIMENTAL / VSM 5120 + MSAA 8x + clarity 15
echo 7 - SSAA geometria EXPERIMENTAL / 150%% + MSAA 2x
echo 8 - Sombras suaves EXPERIMENTAL / Soft VSM: MSAA 8x + mild field filter
echo 9 - TESTE INTEGRADO / Integrated test: 8x + SSAA 125%% + AF + A2C + SMAA Ultra + VSM filter
echo H - TESTE INTEGRADO HD / Integrated HD: same as 9, VSM 5120 instead of filter
echo Q - Sair / Quit without changes
echo.
choice /C 123456789HQ /N /M "Escolha / Choose: "
if errorlevel 255 goto :fail
if errorlevel 11 goto :done
if errorlevel 10 goto :ph
if errorlevel 9 goto :p9
if errorlevel 8 goto :p8
if errorlevel 7 goto :p7
if errorlevel 6 goto :p6
if errorlevel 5 goto :p5
if errorlevel 4 goto :p4
if errorlevel 3 goto :p3
if errorlevel 2 goto :p2
if errorlevel 1 goto :p1
goto :done
:p1
set "PROFILE=01_MUITO_LEVE_FXAA"
goto :apply
:p2
set "PROFILE=02_LEVE_MSAA2"
goto :apply
:p3
set "PROFILE=03_EQUILIBRADO_MSAA4"
goto :apply
:p4
set "PROFILE=04_QUALIDADE_MSAA8"
goto :apply
:p5
set "PROFILE=05_MAXIMO_EXPERIMENTAL"
echo.
echo SMAA requires INSTALAR_SMAA.cmd if not already installed.
echo AF and A2C are experimental. / AF e A2C sao experimentais.
choice /C SN /N /M "Aplicar mesmo assim? / Apply anyway? S=yes N=no: "
if errorlevel 255 goto :fail
if errorlevel 2 goto :done
if not errorlevel 1 goto :done
goto :apply
:p6
set "PROFILE=07_SOMBRAS_VSM5120"
echo.
echo EXPERIMENTAL: exact audited Peach Ball EXE only; possible artifacts or VRAM use.
echo Reinicio necessario / Restart required. F4 disabled if VSM hook installed.
choice /C SN /N /M "Aplicar mesmo assim? / Apply anyway? S=yes N=no: "
if errorlevel 255 goto :fail
if errorlevel 2 goto :done
if not errorlevel 1 goto :done
goto :apply
:p7
set "PROFILE=08_SSAA150_MSAA2"
echo.
echo EXPERIMENTAL: private geometry only, not full-game resolution.
echo Compare F4; RenderScale=100 + restart restores native size.
choice /C SN /N /M "Aplicar mesmo assim? / Apply anyway? S=yes N=no: "
if errorlevel 255 goto :fail
if errorlevel 2 goto :done
if not errorlevel 1 goto :done
goto :apply
:p8
set "PROFILE=09_SOMBRAS_SUAVES"
echo.
echo EXPERIMENTAL: native 4096 field map only, live MSAA required.
echo Adds about 128 MiB and a filter pass; possible light bleeding or slowdowns.
echo Compare profiles 4 and 8. VSMFilter=0 disables after restart.
choice /C SN /N /M "Aplicar mesmo assim? / Apply anyway? S=yes N=no: "
if errorlevel 255 goto :fail
if errorlevel 2 goto :done
if not errorlevel 1 goto :done
goto :apply
:p9
set "PROFILE=10_INTEGRADO_SUAVE"
echo.
echo EXPERIMENTAL: MSAA 8x + SSAA 125%% + selective AF/LOD/A2C.
echo SMAA Ultra requires INSTALAR_SMAA.cmd if not already installed.
echo VSM filter uses native 4096 map; approximately 128 MiB extra.
echo F4 compares runtime effects. / F4 compara os efeitos em tempo real.
echo Veja TESTE_FINAL_PTBR.txt / Read FINAL_TEST_EN.txt.
goto :confirm_integrated
:ph
set "PROFILE=11_INTEGRADO_HD"
echo.
echo EXPERIMENTAL: same effects as profile 9, but VSM 5120 instead of filter.
echo SMAA Ultra requires INSTALAR_SMAA.cmd if not already installed.
echo Exact audited EXE only; F4 blocked if native VSM hook is installed.
echo Compare after restart. / Compare apos reiniciar.
:confirm_integrated
choice /C SN /N /M "Aplicar mesmo assim? / Apply anyway? S=yes N=no: "
if errorlevel 255 goto :fail
if errorlevel 2 goto :done
if not errorlevel 1 goto :done
goto :apply
:apply
if not exist "Perfis\%PROFILE%.ini" goto :fail
rem Keep each prior user INI, never overwrite an existing backup.
if not exist "GkarielGraphics.ini" goto :copy_profile
set /a N=1 >nul
:backup_loop
if exist "GkarielGraphics.ini.backup.%N%" goto :next_backup
copy /B /Y "GkarielGraphics.ini" "GkarielGraphics.ini.backup.%N%" >nul
if errorlevel 1 goto :fail
echo Backup: GkarielGraphics.ini.backup.%N%
goto :copy_profile
:next_backup
set /a N+=1 >nul
if %N% GTR 9999 goto :fail
goto :backup_loop
:copy_profile
copy /B /Y "Perfis\%PROFILE%.ini" "GkarielGraphics.ini" >nul
if errorlevel 1 goto :fail
echo.
echo Perfil aplicado / Profile applied: %PROFILE%
echo Abra o jogo. / Start the game.
echo F4: compare runtime effects, except with native VSM hook or global AF.
echo Leia TESTE_FINAL_PTBR.txt / Read FINAL_TEST_EN.txt.
echo Salve o log antes de reabrir o jogo: SALVAR_TESTE.cmd
echo Save the log before restarting: SALVAR_TESTE.cmd
echo F5 muda MSAA durante a sessao se SceneSamples nao for 0.
echo F5 cycles MSAA during the session if SceneSamples is not 0.
goto :done
:wrong_folder
echo Extraia o pacote ao lado de SKPeachBall.exe.
echo Extract the package next to SKPeachBall.exe.
goto :fail
:fail
echo Falha / Failed. Preserve ou restaure o backup. / Keep or restore your backup.
popd
pause
exit /b 1
:fail_nopop
echo Nao foi possivel abrir a pasta. / Could not open folder.
pause
exit /b 1
:done
popd
pause
exit /b 0
