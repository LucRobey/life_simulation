@echo off
rem Double-click to play The Keeper. The page opens in your browser; close this window to stop.
cd /d "%~dp0.."
python -m keeper
if errorlevel 1 pause
