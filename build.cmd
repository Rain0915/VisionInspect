@echo off
cd /d "%~dp0"
python -m PyInstaller --noconfirm --windowed --onedir --name VisionInspect --icon app.ico --add-data "app.ico;." main.py
