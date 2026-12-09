@echo off
setlocal
"%~dp0.venv\Scripts\python.exe" -m projectbench serve %*
exit /b %errorlevel%
