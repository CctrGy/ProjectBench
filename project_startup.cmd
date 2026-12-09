@echo off
setlocal
powershell.exe -NoLogo -NoProfile -File "%~dp0windows_startup.ps1" %*
set "projectbench_exit=%errorlevel%"
if not "%projectbench_exit%"=="0" (
    echo No se pudo configurar el inicio automatico. Revisa el mensaje anterior.
    pause
)
exit /b %projectbench_exit%
