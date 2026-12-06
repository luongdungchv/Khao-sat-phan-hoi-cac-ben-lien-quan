@echo off
rem Khoi dong phan mem Khao sat phan hoi (chi chay tren may nay, 127.0.0.1).
chcp 65001 >nul
cd /d "%~dp0"
if not exist "python\python.exe" (
  echo Chua co Python di dong trong thu muc python\.
  echo Chay: powershell -ExecutionPolicy Bypass -File scripts\chuan_bi_python.ps1
  pause
  exit /b 1
)
if not exist "ung_dung\static\index.html" (
  echo Chua co giao dien da build ^(ung_dung\static^). Xem README.md.
  pause
  exit /b 1
)
start "Khao sat phan hoi" /min "python\python.exe" -m ung_dung
