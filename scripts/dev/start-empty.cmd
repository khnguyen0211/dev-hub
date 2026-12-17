@echo off
rem Double-click: like start.cmd, but a first start (after reset) creates only the owner, no sample data.
start "" powershell -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "%~dp0start.ps1" -Empty
