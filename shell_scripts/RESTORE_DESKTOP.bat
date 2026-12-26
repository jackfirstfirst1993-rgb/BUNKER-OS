@echo off
chcp 65001 >nul
reg delete "HKCU\Software\Microsoft\Windows NT\CurrentVersion\Winlogon" /v Shell /f >nul 2>&1
echo.
echo [OK] Default Windows Desktop (explorer.exe) restored!
echo [OK] Стандартный рабочий стол Windows (explorer.exe) восстановлен!
pause
