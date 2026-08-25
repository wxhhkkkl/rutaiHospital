@echo off
setlocal
cd /d "%~dp0"

echo ============================================
echo   rutaiHospital Backend - 开发环境启动
echo   API 文档: http://localhost:8000/docs
echo ============================================
echo.

if not exist ".venv\Scripts\python.exe" (
    echo 创建 Python 虚拟环境 .venv ...
    python -m venv .venv
    if errorlevel 1 (
        echo [ERROR] 创建虚拟环境失败，请确认已安装 Python 3.11+
        pause
        exit /b 1
    )
)

call .venv\Scripts\activate.bat

python -c "import fastapi" >nul 2>&1
if errorlevel 1 (
    echo 安装后端依赖 requirements.txt ...
    pip install -r requirements.txt
    if errorlevel 1 (
        echo [ERROR] 依赖安装失败
        pause
        exit /b 1
    )
)

echo 启动后端 API: http://localhost:8000/docs
echo 按 Ctrl+C 停止。
echo.
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

endlocal
