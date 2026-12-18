@echo off
chcp 65001 >nul
setlocal
title 白银之城 数值测试与实时调参工作台 v3.0 [局域网共享模式]

set "ROOT=%~dp0"
echo [INFO] 正在以【局域网共享模式 (0.0.0.0)】启动工作台，同网段设备可通过控制台显示的局域网 IP 远程调参...
if exist "%ROOT%SilverPalaceWorkbench.exe" (
    "%ROOT%SilverPalaceWorkbench.exe" --lan --open-browser %*
    if errorlevel 1 pause
    exit /b %ERRORLEVEL%
)
python "%ROOT%server\app.py" --lan --port 18080 --bridge-port 18990 --open-browser %*
pause
