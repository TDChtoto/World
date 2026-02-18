@echo off
setlocal

echo [World Archive Installer] Запуск установщика для Windows 11...

powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0Installer-Windows11.ps1"

if %ERRORLEVEL% NEQ 0 (
  echo [World Archive Installer] Произошла ошибка установки.
  pause
  exit /b %ERRORLEVEL%
)

echo [World Archive Installer] Готово.
