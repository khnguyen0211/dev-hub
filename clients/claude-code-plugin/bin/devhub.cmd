@echo off
rem dev-hub CLI launcher for cmd and PowerShell on Windows.
setlocal
set "PYTHONPATH=%~dp0..;%PYTHONPATH%"
python -m devhub_cli %*
exit /b %ERRORLEVEL%
