#!/usr/bin/env bash
# rutaiHospital Backend - 开发环境启动脚本 (Linux/macOS)
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON="${PYTHON:-python3}"
command -v "$PYTHON" >/dev/null 2>&1 || PYTHON=python

echo "============================================"
echo "  rutaiHospital Backend - 开发环境启动"
echo "  API 文档: http://localhost:8000/docs"
echo "============================================"
echo

cd "$ROOT_DIR"

if [ ! -x ".venv/bin/python" ]; then
  echo "创建 Python 虚拟环境 .venv ..."
  "$PYTHON" -m venv .venv
fi

# shellcheck disable=SC1091
source .venv/bin/activate

if ! python -c "import fastapi" >/dev/null 2>&1; then
  echo "安装后端依赖 requirements.txt ..."
  pip install -r requirements.txt
fi

echo "启动后端 API: http://localhost:8000/docs"
echo "按 Ctrl+C 停止。"
echo
exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
