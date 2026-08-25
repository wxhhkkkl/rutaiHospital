# Quickstart: 后台管理 RBAC 角色管理（含医生与患者管理）

**Branch**: `001-rbac-role-management` | **Date**: 2026-08-25
本地开发环境搭建与运行指南。生产部署细节由实现阶段补充。

## 前置条件

- Python 3.11+
- Node.js 18+ / npm
- 远程 MySQL `rthospital`（用户指定数据库）访问凭据（host/port/user/password）
- Git

## 1. 后端（FastAPI）

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 配置环境变量（参考 .env.example）
cp .env.example .env
# 编辑 .env: 填写 MySQL rthospital 连接串、JWT_SECRET、TOKEN_EXPIRE_MINUTES 等
```

应用数据库迁移并初始化种子数据（内置系统管理员角色/账户，用户名 `admin`，首次登录强制改密）：

```bash
alembic upgrade head
python -m app.seed
```

启动开发服务：

```bash
uvicorn app.main:app --reload --port 8000
```

- API 文档（Swagger UI）：`http://localhost:8000/docs`
- 契约所定义接口基路径：`/api/v1`

## 2. 前端（Vue Admin）

```bash
cd frontend
npm install
npm run dev
```

- 开发服务默认 `http://localhost:5173`，Vite 代理 `/api` → `http://localhost:8000`
- 登录默认账户 `admin`，初始密码见 seed 输出/环境配置；首次登录强制修改密码。

## 3. 运行测试（TDD 强制）

```bash
# 后端：单元 + 集成 + 契约测试
cd backend
pytest                                    # 全部
pytest tests/unit                         # 单元
pytest tests/contract -m contract         # 契约测试（校验 contracts/api.md 形状）

# 前端
cd frontend
npm run test                              # Vitest 单元/组件测试
```

测试为项目不可协商要求：任何新功能先写失败测试，再实现转绿（宪法原则二）。

## 4. 常见任务

| 任务 | 命令 |
|------|------|
| 数据库迁移（结构变更） | `cd backend && alembic revision --autogenerate -m "msg" && alembic upgrade head` |
| 重置种子数据 | `cd backend && python -m app.seed --reset` |
| 契约测试 | `cd backend && pytest tests/contract -m contract` |

## 5. 已知约束

- 数据仅存于远程 MySQL `rthospital`；本地开发需网络可达该库。
- HIS 系统对接属 v2 范围，本版本仅数据模型预留扩展能力。
- 患者敏感字段脱敏以后端为唯一事实源；前端不做二次解密。
