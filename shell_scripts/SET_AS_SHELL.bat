@echo off
chcp 65001 >nul
set "TARGET=%~dp0..\BunkerTerminal.exe"
if not exist "%TARGET%" (
    echo [ERROR / ОШИБКА] BunkerTerminal.exe not found in root folder! / Файл BunkerTerminal.exe не найден!
    pause
    exit /b 1
)
for %%I in ("%TARGET%") do set "FULL_PATH=%%~fI"
reg add "HKCU\Software\Microsoft\Windows NT\CurrentVersion\Winlogon" /v Shell /t REG_SZ /d "\"%FULL_PATH%\"" /f
echo.
echo [OK] BUNKER-OS set as Windows Shell! / Терминал назначен оболочкой Windows!
echo Run RESTORE_DESKTOP.bat or press F12 inside terminal to restore Explorer.
echo Для возврата к стандартному рабочему столу запустите RESTORE_DESKTOP.bat или нажмите F12 в терминале.
pause
