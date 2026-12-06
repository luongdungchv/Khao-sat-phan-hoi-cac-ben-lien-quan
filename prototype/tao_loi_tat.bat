@echo off
rem Tao loi tat "Khao sat phan hoi" tren Desktop tro toi khoi_dong.bat.
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -Command "$s=(New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Desktop')+'\Khao sat phan hoi.lnk'); $s.TargetPath='%~dp0khoi_dong.bat'; $s.WorkingDirectory='%~dp0'; $s.WindowStyle=7; $s.Save()"
echo Da tao loi tat tren Desktop.
pause
