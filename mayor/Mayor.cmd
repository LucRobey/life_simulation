@echo off
rem Double-click to play The Mayor. The page opens in your browser; close this window to stop.
cd /d "%~dp0.."
python -m mayor
if errorlevel 1 pause
