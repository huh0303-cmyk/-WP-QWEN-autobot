@echo off
chcp 65001 >nul
title London Web Publisher - Install
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0setup.ps1"
if errorlevel 1 (
  echo.
  echo 설치가 완료되지 않았습니다. 위 안내를 확인해 주세요.
  pause
  exit /b 1
)
exit /b 0
