@echo off
chcp 65001 >nul
setlocal
title 白银之城 数值测试与实时调参工作台 v3.5 [局域网共享与手机扫码遥控模式]

set "ROOT=%~dp0"
echo [INFO] 正在以【局域网共享模式 (0.0.0.0)】启动工作台，手机可在网页顶部点「手机扫码遥控」直连大按钮触控台...
if exist "%ROOT%SilverPalaceWorkbench.exe" (
    "%ROOT%SilverPalaceWorkbench.exe" --lan --open-browser %*
    if errorlevel 1 pause
    exit /b %ERRORLEVEL%
)
python "%ROOT%server\app.py" --lan --port 18080 --bridge-port 18990 --open-browser %*
pause
