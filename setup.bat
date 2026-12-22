@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Setup - Smart Library

echo ==========================================
echo  智能图书馆管理系统 - 环境安装
echo ==========================================
echo.

where python >nul 2>nul
if errorlevel 1 (
    echo [错误] 没找到 python 命令。
    echo        请先安装 Python 3.11~3.13 的 64 位版本，安装时勾选 "Add python.exe to PATH"。
    echo        下载地址： https://www.python.org/downloads/windows/
    echo.
    pause
    exit /b 1
)

for /f "tokens=2" %%v in ('python -V 2^>^&1') do set "PYVER=%%v"
echo [0/4] 检测到 Python %PYVER%
echo.

if not exist ".venv\Scripts\python.exe" (
    echo [1/4] 创建虚拟环境 .venv ...
    python -m venv .venv
    if errorlevel 1 (
        echo [错误] 虚拟环境创建失败。
        pause
        exit /b 1
    )
) else (
    echo [1/4] 已存在 .venv，跳过创建
)

echo.
echo [2/4] 安装依赖（合计约 150 MB，首次 2~5 分钟，请勿关闭窗口）...
echo       其中 MNN 5.8 MB 有时下载很慢，属正常现象。
echo.
set "PIP=.venv\Scripts\python.exe -m pip --disable-pip-version-check"
%PIP% install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple --timeout 120 --retries 5
if errorlevel 1 (
    echo.
    echo [提示] 镜像源失败，改用官方源重试 ...
    %PIP% install -r requirements.txt --timeout 120 --retries 5
)
if errorlevel 1 (
    echo.
    echo [警告] 完整依赖安装失败。尝试只装最小依赖（Flask + numpy）...
    %PIP% install flask numpy -i https://pypi.tuna.tsinghua.edu.cn/simple --timeout 120
    if errorlevel 1 (
        echo [错误] 依赖安装失败，请检查网络后重新运行本脚本。
        pause
        exit /b 1
    )
    echo.
    echo [说明] 已装最小依赖：系统可以运行，但向量检索会降级为本地余弦。
    echo        想启用 SeekDB，请稍后单独执行：
    echo            .venv\Scripts\pip install pyseekdb pylibseekdb
)

echo.
echo [3/4] 初始化数据库与演示数据（首次会构建向量索引，约 5~30 秒）...
".venv\Scripts\python.exe" init_data.py

echo.
echo [4/4] 安装完成。
echo.
echo   启动：双击 run.bat   或执行 .venv\Scripts\python.exe app.py
echo   浏览器： http://127.0.0.1:5000
echo   管理员 admin / admin123      读者 2023000001 / 123456
echo.
pause