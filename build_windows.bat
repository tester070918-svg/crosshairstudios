@echo off
chcp 65001 >nul
title Crosshair Studio - Build one EXE
echo This builds ONE portable EXE. Python is needed only on the build computer.
py -m pip install --upgrade pip
py -m pip install -r requirements.txt
py -m PyInstaller --noconfirm --clean --onefile --windowed --name CrosshairStudio --collect-all PySide6 main.py
echo.
echo Result: dist\CrosshairStudio.exe
pause
