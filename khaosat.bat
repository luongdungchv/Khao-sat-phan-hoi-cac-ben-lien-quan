@echo off
rem Chay bo cong cu bang moi truong Python cua du an. Vi du: khaosat chay dot_tong_hop\2025-2026_GVCN_THPTChuyen.json
chcp 65001 >nul
"%~dp0venv\Scripts\python.exe" "%~dp0khaosat.py" %*
