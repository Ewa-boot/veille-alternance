@echo off
cd /d "%~dp0"
python -m alternance collecter --alerte --ouvrir
if errorlevel 1 pause
