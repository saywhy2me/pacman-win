@echo off
echo ================================================
echo  Building Pac-Man for Windows
echo ================================================
echo.

cd /d "%~dp0.."

echo Installing dependencies...
pip install pyinstaller pygame numpy
if errorlevel 1 (
    echo ERROR: pip install failed.
    pause
    exit /b 1
)

echo.
echo Building executable...
pyinstaller --onefile --windowed --name PacMan ^
  --add-data "src;src" ^
  src\main.py

if errorlevel 1 (
    echo ERROR: PyInstaller build failed.
    pause
    exit /b 1
)

echo.
echo ================================================
echo  Build complete!
echo  Executable: dist\PacMan.exe
echo ================================================
pause
