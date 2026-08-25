# Implementation Plan: 后台管理 RBAC 角色管理（含医生与患者管理）

**Branch**: `001-rbac-role-management` | **Date**: 2026-08-25 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `specs/001-rbac-role-management/spec.md`

## Summary

本功能为医院后台管理系统实现 RBAC 角色权限管理，并附带医生管理与患者管理模块。系统管理员可创建/编辑/停用角色、按「模块 × 操作」分配权限，并创建账户分配角色；内置系统管理员角色与账户受保护（不可删除/停用/降权）。系统记录完整操作审计日志，患者敏感字段（证件号/联系电话/病历号）按角色可见级别脱敏，密码采用基础安全策略（复杂度 + 失败锁定 + 强制改密）。数据持久化于远程 MySQL `rthospital`，按中型规模（医生 ≤ 1,000、患者 ≤ 100,000）设计。

技术方案：后端 Python + FastAPI 提供 REST API（SQLAlchemy 2.0 + MySQL），管理端 Vue 3 + Element Plus 消费 API；认证采用 JWT bearer token；RBAC 采用 用户↔角色↔权限 多对多模型，并在患者敏感字段上叠加「完整/脱敏」可见级别；所有跨端接口契约在 `contracts/` 定义并由契约测试约束。

## Technical Context

**Language/Version**: Python 3.11 (backend)；Vue 3 (admin frontend)  
**Primary Dependencies**: FastAPI、SQLAlchemy 2.0、PyMySQL、passlib[bcrypt]、PyJWT (backend)；Vue 3、Vue Router、Pinia、Element Plus、Axios (frontend)  
**Storage**: MySQL `rthospital`（远程，用户指定）  
**Testing**: pytest + httpx (backend)；Vitest + Vue Test Utils (frontend)  
**Target Platform**: Linux server (backend API)；现代浏览器 (admin web)  
**Project Type**: web-service (FastAPI backend) + web-application (Vue admin)  
**Performance Goals**: 管理操作页面响应 < 2s；中型规模下列表查询/检索 < 2s  
**Constraints**: 远程 MySQL rthospital；RBAC + 敏感字段脱敏 + 操作审计 + 基础密码策略；HIS 对接为 v2 范围外  
**Scale/Scope**: 中型——医生 ≤ 1,000、患者 ≤ 100,000、后台用户 ≤ 100

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| # | Constitution Gate | Status | Notes |
|---|-------------------|--------|-------|
| 1 | 技术栈：后端 Python + FastAPI、管理端 Vue | PASS | 本计划采用 FastAPI + Vue 3 |
| 2 | TDD 强制（Red-Green-Refactor） | PASS | tasks.md 中所有功能任务以失败测试起步，测试与功能一同交付 |
| 3 | 范围纪律：只实现当前需求 | PASS | 仅后台管理 RBAC + 医生/患者模块；小程序端与 HIS 同步不在本功能范围 |
| 4 | 重大重构需澄清 | PASS | 全新功能，无既有代码需重构 |
| 5 | 不猜测：未知项标注 NEEDS CLARIFICATION | PASS | 技术未知项在 research.md 中决策并记录备选方案 |
| 6 | 跨端契约在 contracts/ 定义并由契约测试约束 | PASS | contracts/ 定义 admin API 契约，契约测试约束前后端一致性 |

## Project Structure

### Documentation (this feature)

```text
specs/001-rbac-role-management/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
backend/
├── app/
│   ├── main.py                # FastAPI 应用入口
│   ├── core/                  # 配置、安全(JWT/密码哈希)、依赖注入
│   ├── models/                # SQLAlchemy 模型
│   ├── schemas/               # Pydantic 请求/响应模型
│   ├── api/                   # 路由
│   │   ├── auth.py            # 登录/当前用户
│   │   ├── roles.py           # 角色管理
│   │   ├── users.py           # 账户管理
│   │   ├── doctors.py         # 医生管理
│   │   ├── patients.py        # 患者管理
│   │   └── audit.py           # 审计日志
│   ├── services/              # 业务逻辑(权限校验、审计写入、字段脱敏)
│   └── seed.py                # 种子:默认系统管理员角色/账户
├── alembic/                   # 数据库迁移
├── tests/
│   ├── contract/              # 契约测试
│   ├── integration/           # 集成测试
│   └── unit/                  # 单元测试
├── requirements.txt
└── .env.example

frontend/
├── src/
│   ├── api/                   # Axios API 客户端(与 contracts/ 对齐)
│   ├── router/                # 路由与权限守卫
│   ├── stores/                # Pinia 状态(登录、权限)
│   ├── views/                 # 页面:登录、角色、账户、医生、患者、审计
│   ├── components/            # 通用组件(脱敏显示、审计表等)
│   └── utils/                 # 工具(脱敏规则、权限指令等)
├── tests/                     # Vitest 单元/组件测试
├── package.json
└── vite.config.ts
```

**Structure Decision**: 采用 Web 应用结构（Option 2）——`backend/`（FastAPI）与 `frontend/`（Vue admin）两个项目，职责边界清晰：后端提供 REST API，管理端消费 API。这与宪法「三端职责边界」一致；小程序端不在本功能范围，故不建对应目录。

## Complexity Tracking

> 无宪法违反项，此表留空。
