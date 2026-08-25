# Data Model: 后台管理 RBAC 角色管理（含医生与患者管理）

**Date**: 2026-08-25 | **Branch**: `001-rbac-role-management`
**Database**: MySQL `rthospital`（远程，用户指定）| **ORM**: SQLAlchemy 2.0

实体来自 spec.md 的 Key Entities，并按 FR-001~019 补全字段、约束与状态迁移。

---

## 实体关系总览

```text
sys_permission <--(sys_role_permission)--> sys_role <--(sys_user_role)--> sys_user
                                                        |
                                              (data_visibility_level: full/masked)
doctor.account_id ──► sys_user.id  (可选:医生可选关联后台账户)
doctor.department_id ──► department.id  (医生归属科室)
audit_log.actor_id ──► sys_user.id  (冗余 actor_name 快照)
```

- 用户 ↔ 角色：多对多（FR-004 多角色）
- 角色 ↔ 权限：多对多（FR-003）
- 医生 → 用户：可选一对一（假设:可选关联后台账户）
- 患者：独立档案，与 HIS 同步预留扩展（v2）

---

## 1. sys_user（用户账户）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | BIGINT PK AI | | |
| username | VARCHAR(64) | **UNIQUE**, NOT NULL | 登录名 |
| display_name | VARCHAR(64) | NOT NULL | 显示名 |
| password_hash | VARCHAR(255) | NOT NULL | bcrypt 哈希（research §2） |
| status | ENUM('enabled','disabled') | NOT NULL, DEFAULT 'enabled' | FR-004 账户停用 |
| is_system | TINYINT(1) | NOT NULL, DEFAULT 0 | 内置账户标记（FR-005） |
| must_change_password | TINYINT(1) | NOT NULL, DEFAULT 1 | 首次登录/重置后强制改密（FR-016） |
| locked_until | DATETIME NULL | | 失败锁定解除时间（FR-015） |
| failed_login_count | INT | NOT NULL, DEFAULT 0 | 连续失败计数（FR-015） |
| last_login_at | DATETIME NULL | | 最后登录时间 |
| created_at / updated_at | DATETIME | NOT NULL | 时间戳 |

**校验/规则**：
- 密码：≥ 8 位且同时含字母与数字（FR-014，service 层校验）。
- 连续 5 次登录失败 → `locked_until = now + 15min`、`failed_login_count` 清零；锁定期间拒绝登录（FR-015）。
- `is_system=1` 的账户：不可删除、不可停用、不可移除系统管理员角色（FR-005）。
- 系统必须至少保留一个具有系统管理权限的账户（FR-009）。

---

## 2. sys_role（角色）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | BIGINT PK AI | | |
| name | VARCHAR(64) | **UNIQUE**, NOT NULL | 角色名称（如"门诊医生"） |
| code | VARCHAR(64) | **UNIQUE**, NOT NULL | 稳定编码（如 `doctor`） |
| description | VARCHAR(255) | NULL | 描述 |
| is_system | TINYINT(1) | NOT NULL, DEFAULT 0 | 内置角色标记（FR-002） |
| data_visibility_level | ENUM('full','masked') | NOT NULL, DEFAULT 'masked' | 患者敏感数据可见级别（FR-017） |
| status | ENUM('enabled','disabled') | NOT NULL, DEFAULT 'enabled' | FR-001 角色停用 |
| created_at / updated_at | DATETIME | NOT NULL | 时间戳 |

**校验/规则**：
- `is_system=1` 的角色：不可删除、不可停用、不可被降权（FR-002）。
- 停用角色的权限立即失效，且不可再分配给新账户（FR-001 验收场景 4）。
- 未显式设置的角色默认 `masked`（FR-017）；系统管理员角色固定 `full`。

---

## 3. sys_permission（权限）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | BIGINT PK AI | | |
| name | VARCHAR(64) | NOT NULL | 权限名称（如"患者管理-查看"） |
| code | VARCHAR(64) | **UNIQUE**, NOT NULL | 编码（如 `patient.view`） |
| module | VARCHAR(32) | NOT NULL | 模块（role/user/doctor/patient/audit） |
| action | VARCHAR(32) | NOT NULL | 操作（view/create/edit/disable） |

**校验/规则**：`code` 为跨端共享的稳定标识，格式 `module.action`；权限为预置数据，由种子脚本注册。

---

## 4. sys_user_role（用户-角色关联）

| 字段 | 类型 | 约束 |
|------|------|------|
| user_id | BIGINT | FK → sys_user.id, 联合 PK |
| role_id | BIGINT | FK → sys_role.id, 联合 PK |

**规则**：一个账户可拥有多个角色（FR-004）；停用账户时清理关联；停用角色不物理删除关联，仅权限失效。

---

## 5. sys_role_permission（角色-权限关联）

| 字段 | 类型 | 约束 |
|------|------|------|
| role_id | BIGINT | FK → sys_role.id, 联合 PK |
| permission_id | BIGINT | FK → sys_permission.id, 联合 PK |

**规则**：一个角色可包含多个权限（FR-003）；`is_system=1` 角色的关键权限（角色/账户/审计管理）不可被移除（FR-002 降权保护）。

---

## 6. department（科室）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | BIGINT PK AI | | |
| name | VARCHAR(64) | **UNIQUE**, NOT NULL | 科室名称 |
| his_id | VARCHAR(64) | **UNIQUE** | HIS 外部 ID（同步关联，可空） |
| status | ENUM('enabled','disabled') | NOT NULL, DEFAULT 'enabled' | 软删除语义 |
| created_at / updated_at | DATETIME | NOT NULL | 时间戳 |

**规则**：科室名称唯一；`his_id` 为与 HIS 同步时关联的外部标识，供日后按 ID 更新数据（HIS 同步为 v2，本次仅数据模型预留）。

## 7. doctor（医生）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | BIGINT PK AI | | |
| name | VARCHAR(64) | NOT NULL | 必填（FR-007） |
| department_id | INT | FK → department.id, NOT NULL | 所属科室（必填） |
| title | VARCHAR(64) | NULL | 职称 |
| license_no | VARCHAR(64) | **UNIQUE** | 执业证号 |
| phone | VARCHAR(20) | NULL | 联系电话 |
| account_id | BIGINT NULL | FK → sys_user.id | 可选关联后台账户 |
| his_id | VARCHAR(64) | **UNIQUE** | HIS 外部 ID（同步关联，可空） |
| status | ENUM('enabled','disabled') | NOT NULL, DEFAULT 'enabled' | 软删除语义（假设） |
| created_at / updated_at | DATETIME | NOT NULL | 时间戳 |

**规则**：执业证号/HIS ID 重复时提示确认；停用后不再出现在可选列表；`department_id` 引用科室（必填）。

---

## 7. patient（患者）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | BIGINT PK AI | | |
| name | VARCHAR(64) | NOT NULL | 必填（FR-008） |
| gender | ENUM('M','F','U') | NULL | 性别 |
| birth_date | DATE | NULL | 出生日期 |
| phone | VARCHAR(20) | NULL | 联系电话（**敏感**） |
| id_card_no | VARCHAR(32) | **UNIQUE** | 证件号（**敏感**） |
| medical_record_no | VARCHAR(32) | **UNIQUE** | 病历号（**敏感**） |
| his_id | VARCHAR(64) | **UNIQUE** | HIS 外部 ID（同步关联，可空） |
| status | ENUM('enabled','disabled') | NOT NULL, DEFAULT 'enabled' | 软删除语义（假设） |
| created_at / updated_at | DATETIME | NOT NULL | 时间戳 |

**规则**：
- 敏感字段（phone/id_card_no/medical_record_no）可见性受 `sys_role.data_visibility_level` 控制（FR-017）：`masked` 角色在 API 响应中收到打码值（如 `138****1234`），`full` 角色收到原始值；脱敏唯一事实源在后端（research §7）。
- 证件号/病历号/HIS ID 重复时提示确认（验收场景 3）；字段结构为 HIS 同步预留（FR-011）。

---

## 8. audit_log（审计日志）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | BIGINT PK AI | | |
| actor_id | BIGINT | FK → sys_user.id | 操作主体 |
| actor_name | VARCHAR(64) | NOT NULL | 主体名快照（防账户改名后失联） |
| module | VARCHAR(32) | NOT NULL | 模块 |
| action | VARCHAR(32) | NOT NULL | 操作类型（create/edit/disable/login 等） |
| target_type | VARCHAR(32) | NOT NULL | 目标对象类型（role/user/doctor/patient/...） |
| target_id | VARCHAR(64) | NULL | 目标对象标识 |
| changes | JSON | NULL | 变更前后关键字段（before/after） |
| created_at | DATETIME | NOT NULL | 操作时间 |

**规则**：
- 与业务操作同一事务写入（research §4）；记录只读，无修改/删除接口（FR-013）。
- 按操作时间、模块、操作人检索（edge case）；查看受独立权限 `audit.view` 控制（FR-018）。
- 保留周期按合规要求确定，归档策略实现阶段确定（假设）。

---

## 状态迁移

### 账户
```text
enabled ──停用──▶ disabled
enabled ──连续5次失败──▶ locked(locked_until=+15min) ──到期/管理员重置──▶ enabled
待改密(must_change_password=1) ──修改密码──▶ 正常(must_change_password=0)
```

### 角色 / 医生 / 患者
```text
enabled ⇄ disabled（软删除语义;停用角色权限立即失效）
```

## 索引建议

- `sys_user.username`（唯一索引）、`sys_role.name`/`sys_role.code`（唯一索引）、`sys_permission.code`（唯一索引）
- `doctor.license_no`、`patient.id_card_no`、`patient.medical_record_no`（唯一索引）
- `audit_log(created_at, module)`、`audit_log(actor_id)`（检索索引，支撑中型规模 SC-011）
