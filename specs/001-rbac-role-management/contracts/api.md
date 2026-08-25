# API Contract: 后台管理（FastAPI Backend ⇄ Vue Admin）

**Date**: 2026-08-25 | **Branch**: `001-rbac-role-management`
**Scope**: 本契约约束管理端（frontend）与后端（backend）之间的 REST 接口。契约测试据此校验前后端一致性（宪法：契约必须由契约测试约束）。

---

## 通用约定

- **Base Path**: `/api/v1`
- **认证**: 除 `POST /auth/login` 外，所有请求须携带 `Authorization: Bearer <JWT>`。
- **权限**: 每个接口标注所需权限编码；无权限返回 `403`，未认证返回 `401`。
- **错误响应**: `{ "detail": "human-readable message" }`
- **分页**: 查询参数 `page`（从 1 起）、`page_size`（默认 20，最大 100）→ 响应 `{ "items": [...], "total": number, "page": number, "page_size": number }`
- **HTTP 状态码**: `200` 成功 / `201` 创建 / `204` 无内容 / `400` 业务规则违反 / `401` 未认证 / `403` 越权 / `404` 不存在 / `409` 冲突（重复、受保护资源） / `422` 请求体校验失败
- **敏感字段脱敏**: 患者接口中，`phone`、`id_card_no`、`medical_record_no` 对 `masked` 可见级别角色返回打码值（如 `138****1234`、`1101**********1234`）；`full` 级别返回原始值。脱敏唯一事实源在后端。

## 权限编码注册表（跨端共享）

| 编码 | 模块-操作 | 说明 |
|------|-----------|------|
| `role.view` / `role.create` / `role.edit` / `role.disable` | 角色管理 | 查看/新增/编辑/停用角色 |
| `user.view` / `user.create` / `user.edit` / `user.disable` | 账户管理 | 查看/新增/编辑/停用账户 |
| `department.view` / `department.create` / `department.edit` / `department.disable` | 科室管理 | 查看/新增/编辑/停用科室 |
| `doctor.view` / `doctor.create` / `doctor.edit` / `doctor.disable` | 医生管理 | 查看/新增/编辑/停用医生 |
| `patient.view` / `patient.create` / `patient.edit` / `patient.disable` | 患者管理 | 查看/新增/编辑/停用患者 |
| `audit.view` | 审计日志 | 查看/检索审计日志（FR-018） |

---

## 认证 Auth

### POST `/auth/login`
登录获取 JWT。无需认证。

请求：
```json
{ "username": "admin", "password": "********" }
```
响应 `200`：
```json
{
  "access_token": "<jwt>",
  "token_type": "bearer",
  "expires_in": 43200,
  "user": { "id": 1, "username": "admin", "display_name": "系统管理员" },
  "permissions": ["role.view", "...", "audit.view"]
}
```
错误：`400` 密码错误；`401` 用户名不存在；`403` 账户停用/锁定。

**业务规则（FR-014/015/016）**：密码复杂度在登录前由 service 校验；连续 5 次失败 → 锁定 15 分钟；`must_change_password=1` 时登录成功但 `user.must_change_password=true`，前端强制跳转改密页。

### GET `/auth/me`
当前登录用户及其权限。权限：任意已认证用户。

响应 `200`：同 login 中的 `user` + `permissions`。

### POST `/auth/change-password`
首次登录/重置后强制改密（FR-016）。权限：任意已认证用户。

请求：`{ "old_password": "...", "new_password": "..." }`
响应：`204`。新密码须满足复杂度（≥8 位含字母数字）；成功后 `must_change_password=false`。

---

## 权限与角色 Permissions & Roles

### GET `/permissions`
权限编码清单（按模块分组）。权限：`role.view`。

响应 `200`：
```json
{ "modules": { "role": ["view","create","edit","disable"], "patient": ["view","create","edit","disable"], "...": "..." } }
```

### GET `/roles`
分页角色列表。权限：`role.view`。

请求：`?page=1&page_size=20&keyword=<角色名/编码>`
响应 `200`：
```json
{ "items": [{ "id": 1, "name": "系统管理员", "code": "admin", "is_system": true, "data_visibility_level": "full", "status": "enabled" }], "total": 1, "page": 1, "page_size": 20 }
```

### POST `/roles`
新增角色。权限：`role.create`。

请求：
```json
{ "name": "门诊医生", "code": "doctor", "description": "门诊科室医生", "data_visibility_level": "masked", "permission_codes": ["patient.view"] }
```
响应 `201`：角色对象（含 `permission_codes`）。
错误：`409` 名称或编码重复。

### GET `/roles/{id}`
角色详情（含权限与用户数）。权限：`role.view`。

响应 `200`：角色对象 + `permission_codes: [...]` + `user_count: n`。

### PUT `/roles/{id}`
编辑角色（名称、描述、可见级别、权限）。权限：`role.edit`。

请求：同 POST。响应 `200`。
错误：`403` 尝试移除内置系统管理员角色的关键权限（降权保护，FR-002）；`409` 名称/编码重复。

### PATCH `/roles/{id}/status`
停用/启用角色。权限：`role.disable`。

请求：`{ "status": "disabled" | "enabled" }`
响应 `200`。
错误：`403` 内置系统管理员角色不可停用（FR-002）；`409` 角色仍被启用账户使用（需确认后停用，验收场景 4）。

---

## 账户 Users

### GET `/users`
分页账户列表。权限：`user.view`。

请求：`?page=1&page_size=20&keyword=<用户名/显示名>`
响应 `200`：`{ items: [{ id, username, display_name, status, is_system, must_change_password, locked_until, role_ids, created_at }], total, page, page_size }`

### POST `/users`
新增账户并分配角色。权限：`user.create`。

请求：
```json
{ "username": "reception1", "display_name": "挂号员一号", "password": "Abc12345", "role_ids": [2, 3] }
```
响应 `201`：账户对象（不含密码）；`must_change_password=true`（FR-016）。
错误：`409` 用户名重复。

### GET `/users/{id}`
账户详情。权限：`user.view`。响应 `200`：账户对象 + `role_ids`。

### PUT `/users/{id}`
编辑账户（显示名、状态、角色分配）。权限：`user.edit`。

请求：`{ "display_name": "...", "status": "enabled", "role_ids": [2] }`
响应 `200`。
错误：`403` 内置系统管理员账户不可停用/解除系统管理员角色（FR-005）；`409` 停用最后一个拥有系统管理权限的账户（FR-009）。

### POST `/users/{id}/reset-password`
管理员重置密码（生成临时密码，置 `must_change_password=true`）。权限：`user.edit`。

请求：`{ "new_password": "Temp1234" }` 或省略由系统生成。
响应 `200`：`{ "temporary_password": "..." }`（仅返回一次）。
错误：`403` 内置系统管理员账户不可由普通管理员重置（仅系统管理员角色可操作）。

---

## 科室 Departments

### GET `/departments`
分页科室列表（支持关键字检索）。权限：`department.view`。

请求：`?page=1&page_size=20&keyword=<科室名称/HIS ID>`
响应 `200`：`{ items: [{ id, name, his_id, status }], total, page, page_size }`

### POST `/departments`
新增科室。权限：`department.create`。

请求：`{ "name": "内科", "his_id": "HIS-DEPT-01" }`（`his_id` 可空）
响应 `201`。错误：`409` 科室名称或 HIS ID 重复。

### GET `/departments/{id}`
科室详情。权限：`department.view`。响应 `200`。

### PUT `/departments/{id}`
编辑科室。权限：`department.edit`。响应 `200`。

### PATCH `/departments/{id}/status`
停用/启用科室。权限：`department.disable`。响应 `200`。

---

## 医生 Doctors

### GET `/doctors`
分页医生列表（支持关键字检索）。权限：`doctor.view`。

请求：`?page=1&page_size=20&keyword=<姓名/执业证号/HIS ID>`
响应 `200`：`{ items: [{ id, name, department_id, department_name, title, license_no, phone, account_id, his_id, status }], total, page, page_size }`

### POST `/doctors`
新增医生。权限：`doctor.create`。

请求：`{ "name": "张伟", "department_id": 1, "title": "副主任医师", "license_no": "1101000001", "phone": "13800000000", "account_id": null, "his_id": "HIS-DOC-0001" }`
响应 `201`。错误：`400` 姓名缺失；`422` 科室不存在；`409` 执业证号或 HIS ID 重复（需确认）。

### GET `/doctors/{id}`
医生详情。权限：`doctor.view`。响应 `200`（含 `department_name`）。

### PUT `/doctors/{id}`
编辑医生。权限：`doctor.edit`。响应 `200`。

### PATCH `/doctors/{id}/status`
停用/启用医生。权限：`doctor.disable`。响应 `200`。

---

## 患者 Patients

### GET `/patients`
分页患者列表（支持关键字检索）。权限：`patient.view`。

请求：`?page=1&page_size=20&keyword=<姓名/证件号/病历号>`
响应 `200`：`{ items: [PatientItem], total, page, page_size }`；`PatientItem` 敏感字段按调用者可见级别脱敏。

### POST `/patients`
新增患者。权限：`patient.create`。

请求：`{ "name": "李芳", "gender": "F", "birth_date": "1990-01-01", "phone": "13900000000", "id_card_no": "110101199001011234", "medical_record_no": "MR000001", "his_id": "HIS-PAT-0001" }`
响应 `201`。错误：`400` 必填缺失（姓名）；`409` 证件号/病历号/HIS ID 重复（需确认）。

### GET `/patients/{id}`
患者详情。权限：`patient.view`。响应 `200`：敏感字段按角色脱敏。

### PUT `/patients/{id}`
编辑患者。权限：`patient.edit`。响应 `200`。

### PATCH `/patients/{id}/status`
停用/启用患者。权限：`patient.disable`。响应 `200`。

---

## 审计日志 Audit Logs

### GET `/audit-logs`
分页审计日志（支持时间、模块、操作人检索）。权限：`audit.view`（FR-018）。

请求：`?page=1&page_size=20&module=patient&actor_id=1&start_time=2026-08-01T00:00:00Z&end_time=2026-08-25T23:59:59Z`
响应 `200`：
```json
{ "items": [{ "id": 1, "actor_id": 3, "actor_name": "挂号员一号", "module": "patient", "action": "create", "target_type": "patient", "target_id": "42", "changes": { "before": null, "after": { "name": "李芳", "phone": "139****0000" } }, "created_at": "2026-08-25T10:00:00Z" }], "total": 1, "page": 1, "page_size": 20 }
```

---

## 保护规则汇总（契约测试必测）

| 场景 | 期望 |
|------|------|
| 尝试删除/停用/降权内置系统管理员角色或账户 | `403` + 明确提示（FR-002/005） |
| 停用最后一个具有系统管理权限的账户 | `409` + 提示（FR-009） |
| 未授权访问某模块/操作 | `403`（SC-003） |
| 脱敏角色获取患者敏感字段 | 返回打码值，原始值不出现在响应中（FR-017/SC-010） |
| 连续 5 次失败登录 | 账户锁定 15 分钟，期间登录 `403`（FR-015） |
| 首次登录/重置后未改密访问受保护操作 | `403`（FR-016） |
| 修改/删除审计记录 | 不存在此类接口（FR-013） |
