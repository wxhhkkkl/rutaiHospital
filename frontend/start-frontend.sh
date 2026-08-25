#!/usr/bin/env bash
# rutaiHospital Frontend - 开发环境启动脚本 (Linux/macOS)
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "============================================"
echo "  rutaiHospital Frontend - 开发环境启动"
echo "  管理端: http://localhost:5173"
echo "============================================"
echo

cd "$ROOT_DIR"

if [ ! -d "node_modules" ]; then
  echo "安装前端依赖 node_modules ..."
  npm install --no-audit --no-fund
fi

echo "启动前端: http://localhost:5173"
echo "按 Ctrl+C 停止。"
echo
exec npm run dev
