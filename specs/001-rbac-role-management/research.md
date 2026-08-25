# Research: 后台管理 RBAC 角色管理（含医生与患者管理）

**Date**: 2026-08-25 | **Branch**: `001-rbac-role-management`
**Purpose**: 解析 plan.md Technical Context 中的技术决策点，为 Phase 1 设计提供依据。所有决策均遵循宪法（Python + FastAPI 后端、Vue 管理端、TDD、范围纪律）。

---

## 1. 认证机制

**Decision**: JWT bearer token（无状态），v1 仅签发 access token（有效时长建议 12h），不引入 refresh token 与 OAuth2 授权码流程。

**Rationale**:
- Vue SPA + REST API 场景下，JWT 免服务端会话存储、天然支持水平扩展，是 FastAPI 生态标准做法。
- 后台为内部管理系统、用户量 ≤ 100，会话时长可接受；省去 refresh token 流转与刷新接口可显著降低 v1 复杂度。
- 前端将 token 存于内存 + `sessionStorage`，路由守卫基于 token 与已加载权限做跳转。

**Alternatives considered**:
- 服务端会话（Session + Cookie）: 需共享会话存储，且与 SPA + 独立 API 组合相比无收益。
- JWT + refresh token: 更安全的续期方案，但对内部后台属过度设计，留待后续需要时引入。

---

## 2. 密码哈希

**Decision**: bcrypt（经 `passlib` 封装）。

**Rationale**: bcrypt 内置盐、抗彩虹表、计算成本可调，是密码哈希的通用安全基线；Python 生态成熟，满足 FR-014 密码复杂度 + FR-015 失败锁定 + FR-016 强制改密的需求。

**Alternatives considered**:
- PBKDF2（hashlib 内置）: 可行但需自行管理盐与迭代参数，易出错。
- Argon2: 更现代的内存硬型算法，但依赖与部署成本略高，v1 无必要。

---

## 3. RBAC 权限模型与校验

**Decision**: 5 张核心表（用户、角色、权限、用户-角色、角色-权限），权限以稳定编码（如 `patient.view`、`patient.create`）注册为可枚举数据；后端在路由层以 FastAPI 依赖（dependency）做「模块 × 操作」校验；患者敏感字段的「完整/脱敏」作为角色属性（`data_visibility_level`）在序列化层应用。

**Rationale**:
- 多对多 RBAC 模型满足 FR-003/FR-004/FR-006 与账户多角色需求，是行业标准结构。
- 权限编码化使前后端与契约测试共享同一套权限标识，避免硬编码字符串漂移。
- 字段脱敏放在序列化层（Pydantic response 构造），一处实现、全端一致，避免在各业务处散落判断。

**Alternatives considered**:
- 硬编码角色判断（`if user.is_admin`）: 不可扩展，违反 RBAC 需求。
- 单独字段级权限表: 复杂度高（FR 选择为「完整/脱敏」两级），v1 用角色属性即可覆盖。

---

## 4. 操作审计日志

**Decision**: 数据库表 `audit_log` 承载审计记录；在 service 层与业务操作同一事务内写入（业务失败则不落审计），记录操作主体、时间、模块、操作类型、目标对象及变更前后关键字段（JSON）。

**Rationale**:
- 满足 FR-012（完整审计）与 SC-007（100% 可追溯）；同一事务保证审计与业务一致，防止「改成功了没记录」。
- 变更前后关键字段以 JSON 快照存储，查询简单、无需为每类操作建表。
- 审计记录只读（FR-013），不提供修改/删除接口；查看走独立权限（FR-018）。

**Alternatives considered**:
- 中间件层面记录: 无法拿到变更前后的业务字段，且与事务边界不一致。
- 独立审计服务/消息队列: 对内部后台过度设计。

---

## 5. 数据库访问与迁移

**Decision**: SQLAlchemy 2.0 ORM + PyMySQL 驱动；Alembic 管理迁移。

**Rationale**:
- SQLAlchemy 是 FastAPI + MySQL 的事实标准 ORM，模型即契约，便于 TDD 中快速建测试库。
- Alembic 使远程 MySQL `rthospital` 的 schema 变更可版本化、可回滚，符合「远程数据库」的运维约束。

**Alternatives considered**:
- 原生 SQL: 无类型与迁移保障，不利于 TDD 与演进。
- Tortoise ORM（异步）: 可用但生态与 FastAPI 集成度弱于 SQLAlchemy。

---

## 6. 测试框架与策略

**Decision**: 后端 pytest + httpx（FastAPI TestClient）；前端 Vitest + Vue Test Utils；契约测试使用共享契约文件（`contracts/`）约束前后端。

**Rationale**:
- pytest + httpx 是 FastAPI 官方推荐测试栈，TestClient 免启动真实服务器即可做 API 层集成测试。
- Vitest 与 Vue 3 组合成熟、启动快，适合组件与 store 测试。
- 契约测试在后端校验响应形状、在前端校验 API 客户端请求/响应映射，满足宪法「契约由契约测试约束」。

**Alternatives considered**:
- unittest 内置库: 功能足够但脚手架与断言体验弱。
- Jest: Vue 3 可用但迁移成本与 Vitest 相比无优势。

---

## 7. 前端管理与权限集成

**Decision**: Vue 3 + Vue Router + Pinia + Element Plus + Axios；登录态存 Pinia（持久化 token），路由守卫按权限元信息控制菜单与页面访问，敏感字段脱敏在展示层复用后端返回的脱敏值（后端为唯一脱敏源）。

**Rationale**:
- 宪法指定管理端 Vue；Element Plus 是 Vue 3 后台管理系统的事实标准组件库，表单项、表格、分页开箱即用。
- 脱敏以后端为准（单一事实源），前端不做二次解密，保证越权场景下前端拿不到原始值（满足 SC-010）。

**Alternatives considered**:
- 前端二次脱敏: 会令原始值到达浏览器，存在泄露风险，否决。
- Tailwind + 自研组件: 增加工作量，后台管理场景 Element Plus 更高效。

---

## 8. 种子数据与默认管理员

**Decision**: `seed.py` 初始化默认系统管理员角色（含全部权限、`data_visibility_level=full`）与默认系统管理员账户（用户名 `admin`），账户密码状态置为「待修改」（满足 FR-016 首次登录强制改密）。

**Rationale**: 满足 FR-002/FR-005/FR-009 与假设「内置管理员账户仅一个、用于首次登录与系统初始化」。

**Alternatives considered**:
- 依赖手工 SQL 初始化: 不可复现、无法被测试覆盖，否决。
