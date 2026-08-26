# Data Model: 在线问诊模块（排班、问诊、工作台、评分）

**Date**: 2026-08-25 | **Branch**: `002-online-consultation`
**Database**: MySQL `rthospital`（既有）| **ORM**: SQLAlchemy 2.0

实体来自 spec.md 的 Key Entities，并按 FR-001~018 补全字段、约束与状态迁移。扩展既有 `Doctor` 实体（新增 `can_online`）。

---

## 实体关系总览

```text
schedule_template 1─N schedule_template_day   N─N doctor (时段内多名医生, 经 schedule_template_day_doctor)
schedule_template 1─N schedule                (来源模板, 可空)
schedule 1─N schedule_doctor  N─1 doctor      (一时段多名医生)
schedule.date×start_time×end_time 唯一        (同日期同一时段唯一；同一起始时间不同结束时间允许)

consultation N─1 patient / doctor
consultation 1─N consultation_message
consultation 1─0..1 rating                  (一问诊一评分)
consultation.appointment_at ──► 电话预约时间段
consultation.trtc_room_id ──► 视频会话标识(预留)
```

- 医生实体复用既有 `doctor`，新增 `can_online` 布尔字段（FR-017）。
- 患者复用既有 `patient` 实体（问诊的患者来源小程序端，关联既有患者档案）。

---

## 1. schedule_template（周排班模板）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | BIGINT PK AI | | |
| name | VARCHAR(64) | **UNIQUE**, NOT NULL | 模板名称 |
| status | ENUM('enabled','disabled') | NOT NULL, DEFAULT 'enabled' | 模板状态 |
| created_at / updated_at | DATETIME | NOT NULL | 时间戳 |

**规则**：模板复用（FR-002）；停用后不可再应用。

## 2. schedule_template_day（模板日）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | BIGINT PK AI | | |
| template_id | BIGINT | FK → schedule_template.id, NOT NULL | 所属模板 |
| weekday | TINYINT | NOT NULL (1-7) | 星期（周一=1） |
| start_time | TIME | NOT NULL | 时段开始时间 |
| end_time | TIME | NOT NULL | 时段结束时间 |

**约束**：`(template_id, weekday, start_time, end_time)` **UNIQUE** —— 一个模板同一星期同一时段唯一。同一星期同一起始时间、不同结束时间的时段（不同医生）允许。同一医生在同一星期不可被安排在重叠时段（FR-006，service 层校验）。

### 2.1 schedule_template_day_doctor（模板日医生关联）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | BIGINT PK AI | | |
| template_day_id | BIGINT | FK → schedule_template_day.id, NOT NULL | 所属模板日 |
| doctor_id | BIGINT | FK → doctor.id, NOT NULL | 时段内医生（一名） |

**约束**：`(template_day_id, doctor_id)` **UNIQUE**；`doctor_id` 仅允许 `can_online=true` 的医生（FR-017）。一个模板日可有 0..N 名医生（一时段多名医生）。

## 3. schedule（具体排班时段）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | BIGINT PK AI | | |
| date | DATE | NOT NULL | 日期 |
| start_time | TIME | NOT NULL | 时段开始时间 |
| end_time | TIME | NOT NULL | 时段结束时间 |
| source_template_id | BIGINT NULL | FK → schedule_template.id | 来源模板（可空） |
| status | ENUM('enabled','disabled') | NOT NULL, DEFAULT 'enabled' | 排班状态 |
| created_at / updated_at | DATETIME | NOT NULL | 时间戳 |

**约束**：`(date, start_time, end_time)` **UNIQUE** —— 同一日期同一时段唯一。同一医生在同一天不可被安排在重叠时段（FR-006，service 层校验）；不同医生的时段可重叠（含同一起始时间、不同结束时间）。
**规则**：应用模板（FR-003）先删除范围内 schedule（含 schedule_doctor）再按模板生成（覆盖 + 前端确认）；单日调整直接改 schedule/schedule_doctor（FR-004）。

### 3.1 schedule_doctor（时段医生关联）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | BIGINT PK AI | | |
| schedule_id | BIGINT | FK → schedule.id, NOT NULL | 所属排班时段 |
| doctor_id | BIGINT | FK → doctor.id, NOT NULL | 时段内医生（一名） |

**约束**：`(schedule_id, doctor_id)` **UNIQUE**；`doctor_id` 仅允许 `can_online=true` 的医生（FR-017）。一个时段可有 0..N 名医生（一时段多名医生）。

## 4. consultation（问诊）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | BIGINT PK AI | | |
| type | ENUM('text','video','phone') | NOT NULL | 问诊类型（FR-001） |
| patient_id | BIGINT | FK → patient.id, NOT NULL | 患者（小程序端来源） |
| doctor_id | BIGINT | FK → doctor.id, NOT NULL | 被选医生（FR-016，患者选择） |
| status | ENUM('pending','ongoing','finished') | NOT NULL, DEFAULT 'pending' | 状态（FR-011） |
| appointment_at | DATETIME NULL | | 电话预约时间段（FR-009，type=phone） |
| appointment_duration | SMALLINT NULL | DEFAULT 30 | 电话预约时长（分钟） |
| trtc_room_id | VARCHAR(64) NULL | | 视频会话标识（预留，FR-010） |
| started_at / ended_at | DATETIME NULL | | 开始/结束时间 |
| created_at / updated_at | DATETIME | NOT NULL | 时间戳 |

**规则**：
- 状态流转：pending → ongoing → finished（FR-011）；视频问诊的 finished 可由小程序端会话结束同步。
- 电话预约（type=phone）：`appointment_at` 必填；同一医生同一日期时间段**不重叠**校验（FR-009）。
- `doctor_id` 仅允许 `can_online=true` 的医生（FR-016/017）。

## 5. consultation_message（问诊消息）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | BIGINT PK AI | | |
| consultation_id | BIGINT | FK → consultation.id, NOT NULL | 所属问诊 |
| sender | ENUM('patient','doctor') | NOT NULL | 发送方 |
| content_type | ENUM('text','image') | NOT NULL | 内容类型 |
| content | TEXT | NOT NULL | 内容（文字或图片地址） |
| is_read | TINYINT(1) | NOT NULL, DEFAULT 0 | 是否已读（FR-018） |
| read_at | DATETIME NULL | | 已读时间 |
| sent_at | DATETIME | NOT NULL | 发送时间 |

**规则**：图文消息按时间顺序完整保留（US2 场景 5）；打开问诊时将对当前医生未读的消息批量置已读（FR-018）；未读数 = 医生待处理问诊未读消息总和（SC-008）。

## 6. rating（评分）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | BIGINT PK AI | | |
| consultation_id | BIGINT | FK → consultation.id, **UNIQUE**, NOT NULL | 所属问诊（一问诊一评分） |
| patient_id | BIGINT | FK → patient.id, NOT NULL | 评分患者 |
| score | TINYINT | NOT NULL (1-5) | 分值（FR-012） |
| comment | VARCHAR(255) NULL | | 文字评价（可选） |
| created_at | DATETIME | NOT NULL | 评分时间 |

**规则**：仅问诊 `finished` 后可评分（FR-013）；唯一约束拦截重复评分（FR-013）；管理用户与医生可查看（FR-014）。

## 医生扩展（复用既有 doctor 实体）

| 新增字段 | 类型 | 约束 | 说明 |
|----------|------|------|------|
| can_online | TINYINT(1) | NOT NULL, DEFAULT 0 | 是否可在线问诊（FR-017） |

---

## 状态迁移

### 问诊
```text
pending ──医生接手/双方开始──▶ ongoing ──结束(双方/小程序会话)──▶ finished
电话预约: appointment_at 到达前处于 pending；到达后可转为 ongoing/finished
```

### 排班 / 模板
```text
enabled ⇄ disabled（软删除语义;停用后不再可应用/不再出现在可预约列表）
```

## 索引建议

- `schedule(date, start_time, end_time)` 唯一索引；`schedule(date)` 范围查询索引；`schedule_doctor(doctor_id)`（工作台/重叠查询）
- `schedule_template_day(template_id, weekday, start_time, end_time)` 唯一索引；`schedule_template_day_doctor(template_day_id, doctor_id)` 唯一索引
- `consultation(doctor_id, status)`（工作台查询）；`consultation(patient_id)`
- `consultation_message(consultation_id, sent_at)`（对话顺序）；`(consultation_id, is_read)`（未读数）
- `rating(consultation_id)` 唯一索引
