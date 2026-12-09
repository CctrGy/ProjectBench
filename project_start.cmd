@echo off
setlocal
title ProjectBench - Servidor web
pushd "%~dp0"
if errorlevel 1 (
    echo No se pudo acceder a la carpeta de ProjectBench.
    pause
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    echo Falta el entorno Python de ProjectBench.
    echo Ejecuta setup.ps1 en esta carpeta antes de iniciar el programa.
    popd
    pause
    exit /b 1
)

".venv\Scripts\python.exe" -m projectbench.launcher %*
set "projectbench_exit=%errorlevel%"
popd
if not "%projectbench_exit%"=="0" (
    echo.
    echo ProjectBench no pudo iniciarse. Revisa el mensaje anterior.
    pause
)
exit /b %projectbench_exit%
