@echo off
REM ============ Build ONEDIR cho BulkMailer GUI ============

cd /d "%~dp0"
rmdir /s /q build 2>nul
rmdir /s /q dist 2>nul
del /q BulkMailer_Pro.spec 2>nul

set BASE=%~dp0

pyinstaller --onedir --windowed --clean --noconfirm ^
  --name "BulkMailer_Pro" ^
  --icon "%BASE%assets\email.ico" ^
  --collect-all pandas --collect-all openpyxl --collect-all jinja2 --collect-all customtkinter ^
  --add-data "%BASE%assets;assets" ^
  gui_mailer.py

if errorlevel 1 (
  echo.
  echo ❌ Build thất bại. Xem log ở trên.
  pause & exit /b 1
)

echo.
echo ✅ Build thành công!
echo Mở: dist\BulkMailer_Pro\BulkMailer_Pro.exe
pause
