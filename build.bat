@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"

echo ==================================================
echo   ResumeFlow - Tek Dosya (.exe) Derleme Araci
echo ==================================================
echo.

set "PYTHON_CMD=python"
if exist ".venv\Scripts\python.exe" (
    set "PYTHON_CMD=.venv\Scripts\python.exe"
)

echo [1/3] PyInstaller kontrol ediliyor...
"%PYTHON_CMD%" -m PyInstaller --version >nul 2>&1
if errorlevel 1 (
    echo PyInstaller bulunamadi. Yukleniyor...
    "%PYTHON_CMD%" -m pip install pyinstaller
    if errorlevel 1 (
        echo HATA: PyInstaller yuklenemedi.
        pause
        exit /b 1
    )
)

echo [2/3] Eski derleme dosyalari temizleniyor...
if exist "build" rmdir /s /q "build"
if exist "dist" rmdir /s /q "dist"

echo [3/3] ResumeFlow.exe olusturuluyor...
"%PYTHON_CMD%" -m PyInstaller ^
    --noconfirm ^
    --clean ^
    --onefile ^
    --windowed ^
    --collect-all customtkinter ^
    --name ResumeFlow ^
    main.py

if errorlevel 1 (
    echo.
    echo HATA: Derleme sirasinda bir sorun olustu!
    pause
    exit /b 1
)

echo.
echo ==================================================
echo   BASARILI! Tek dosya exe olusturuldu:
echo   dist\ResumeFlow.exe
echo ==================================================
echo.
pause
