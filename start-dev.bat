@echo off
setlocal
cd /d "%~dp0"

echo ============================================
echo   rutaiHospital 后台管理 - 开发环境启动
echo   Backend: http://localhost:8000/docs
echo   Frontend: http://localhost:5173
echo ============================================
echo.

REM ---------- Backend (FastAPI) ----------
echo [1/2] 启动后端 API...
cd /d "%~dp0backend"

if not exist ".venv\Scripts\python.exe" (
    echo   创建 Python 虚拟环境 .venv ...
    python -m venv .venv
    if errorlevel 1 (
        echo   [ERROR] 创建虚拟环境失败，请确认已安装 Python 3.11+
        pause
        exit /b 1
    )
)

call .venv\Scripts\activate.bat

python -c "import fastapi" >nul 2>&1
if errorlevel 1 (
    echo   安装后端依赖 requirements.txt ...
    pip install -r requirements.txt
    if errorlevel 1 (
        echo   [ERROR] 依赖安装失败
        pause
        exit /b 1
    )
)

start "rutai-backend" cmd /k "cd /d %~dp0backend && call .venv\Scripts\activate.bat && uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload"

REM ---------- Frontend (Vue) ----------
echo [2/2] 启动前端...
cd /d "%~dp0frontend"

if not exist "node_modules" (
    echo   安装前端依赖 node_modules ...
    call npm install --no-audit --no-fund
    if errorlevel 1 (
        echo   [ERROR] 前端依赖安装失败
        pause
        exit /b 1
    )
)

start "rutai-frontend" cmd /k "cd /d %~dp0frontend && npm run dev"

echo.
echo 启动完成！两个服务已在新窗口运行。
echo   后端 API 文档: http://localhost:8000/docs
echo   管理端页面:   http://localhost:5173
echo 关闭对应窗口即停止该服务。
echo.
pause
endlocal
