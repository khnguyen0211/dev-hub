@echo off
rem Double-click: runs start.ps1 hidden (no terminal); a popup reports the result.
start "" powershell -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "%~dp0start.ps1"
