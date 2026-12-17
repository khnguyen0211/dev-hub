@echo off
rem Double-click: runs reset.ps1 hidden (no terminal); a popup reports the result.
start "" powershell -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "%~dp0reset.ps1"
