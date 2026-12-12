@echo off
setlocal
echo === takeMP3 build ===

where python >nul 2>nul
if errorlevel 1 (
  echo Python not found in PATH.
  exit /b 1
)

python -m pip install --upgrade pip
python -m pip install -r requirements.txt pyinstaller
if errorlevel 1 exit /b 1

if not exist assets\icon.ico (
  echo WARNING: assets\icon.ico not found, building without an icon.
  set ICON_ARG=
) else (
  set ICON_ARG=--icon assets\icon.ico
)

python -m PyInstaller --noconfirm --clean --onefile --windowed ^
  --name takeMP3 ^
  %ICON_ARG% ^
  --add-data "assets;assets" ^
  --collect-all customtkinter ^
  app.py

if errorlevel 1 exit /b 1

echo.
echo Done: dist\takeMP3.exe
endlocal
