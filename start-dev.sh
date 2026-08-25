#!/usr/bin/env bash
# rutaiHospital 后台管理 - 开发环境启动脚本 (Linux/macOS)
# 同时启动 FastAPI 后端 与 Vue 前端；Ctrl+C 一并停止。
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON="${PYTHON:-python3}"
command -v "$PYTHON" >/dev/null 2>&1 || PYTHON=python

echo "============================================"
echo "  rutaiHospital 后台管理 - 开发环境启动"
echo "  Backend:  http://localhost:8000/docs"
echo "  Frontend: http://localhost:5173"
echo "============================================"
echo

# ---------- Backend (FastAPI) ----------
echo "[1/2] 启动后端 API..."
cd "$ROOT_DIR/backend"

if [ ! -x ".venv/bin/python" ]; then
  echo "  创建 Python 虚拟环境 .venv ..."
  "$PYTHON" -m venv .venv
fi

# shellcheck disable=SC1091
source .venv/bin/activate

if ! python -c "import fastapi" >/dev/null 2>&1; then
  echo "  安装后端依赖 requirements.txt ..."
  pip install -r requirements.txt
fi

uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload &
BACKEND_PID=$!

# ---------- Frontend (Vue) ----------
echo "[2/2] 启动前端..."
cd "$ROOT_DIR/frontend"

if [ ! -d "node_modules" ]; then
  echo "  安装前端依赖 node_modules ..."
  npm install --no-audit --no-fund
fi

npm run dev &
FRONTEND_PID=$!

cleanup() {
  echo
  echo "==> 停止服务..."
  kill "$BACKEND_PID" "$FRONTEND_PID" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

echo
echo "启动完成！Ctrl+C 停止全部服务。"
echo "  后端 API 文档: http://localhost:8000/docs"
echo "  管理端页面:   http://localhost:5173"

wait
