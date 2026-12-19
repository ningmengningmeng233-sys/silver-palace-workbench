@echo off
chcp 65001 >nul
setlocal
title 白银之城 数值测试与实时调参工作台 v3.5

set "ROOT=%~dp0"

:: 1. 优先使用免安装独立主程序 SilverPalaceWorkbench.exe（无需安装 Python / VS）
if exist "%ROOT%SilverPalaceWorkbench.exe" (
    echo [INFO] 正在通过免安装独立引擎启动白银之城数值测试工作台 v3.5...
    "%ROOT%SilverPalaceWorkbench.exe" --open-browser %*
    if errorlevel 1 pause
    exit /b %ERRORLEVEL%
)

:: 2. 源码运行回退
echo [INFO] 正在启动白银之城数值测试与实时调参工作台 v3.5 (实机自动侦测直连模式)...
python "%ROOT%server\app.py" --host 127.0.0.1 --port 18080 --bridge-port 18990 --open-browser %*
pause
