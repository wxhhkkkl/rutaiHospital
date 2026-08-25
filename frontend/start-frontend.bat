@echo off
setlocal
cd /d "%~dp0"

echo ============================================
echo   rutaiHospital Frontend - 开发环境启动
echo   管理端: http://localhost:5173
echo ============================================
echo.

if not exist "node_modules" (
    echo 安装前端依赖 node_modules ...
    call npm install --no-audit --no-fund
    if errorlevel 1 (
        echo [ERROR] 依赖安装失败
        pause
        exit /b 1
    )
)

echo 启动前端: http://localhost:5173
echo 按 Ctrl+C 停止。
echo.
call npm run dev

endlocal
