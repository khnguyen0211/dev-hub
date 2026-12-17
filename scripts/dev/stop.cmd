@echo off
rem Double-click: runs stop.ps1 hidden (no terminal); a popup reports the result.
start "" powershell -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "%~dp0stop.ps1"
