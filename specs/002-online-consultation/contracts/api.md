# API Contract: 在线问诊模块（FastAPI Backend ⇄ Vue Admin / 小程序端）

**Date**: 2026-08-25 | **Branch**: `002-online-consultation`
**Scope**: 排班管理、问诊（图文/视频/电话）、医生工作台、评分。契约测试约束前后端一致性。患者侧（创建问诊、评分提交）由小程序端消费同一契约。

---

## 通用约定

- **Base Path**: `/api/v1`；认证 `Authorization: Bearer <JWT>`（复用既有）
- **错误响应**: `{ "detail": "..." }`；状态码沿用既有约定（400/401/403/404/409/422）
- **分页**: `page`（1 起）、`page_size`（默认 20，最大 100）→ `{ items, total, page, page_size }`
- **权限编码新增**：
  - `schedule.view/create/edit/disable` —— 排班管理
  - `consultation.view/create/edit/disable` —— 问诊管理
- **数据作用域**：工作台接口仅返回当前登录医生本人的数据；问诊列表支持按医生过滤。

---

## 排班模板 Schedule Templates

### GET `/schedule-templates`
分页模板列表。权限：`schedule.view`。

请求：`?page=1&page_size=20&keyword=<模板名>`
响应 `200`：`{ items: [{ id, name, status, day_count }], total, page, page_size }`

### POST `/schedule-templates`
新增周模板。权限：`schedule.create`。

请求：
```json
{ "name": "门诊排班模板",
  "days": [ { "weekday": 1, "start_time": "08:00", "end_time": "12:00", "doctor_ids": [3, 5] },
            { "weekday": 1, "start_time": "14:00", "end_time": "18:00", "doctor_ids": [7] } ] }
```
响应 `201`：模板对象（含 `days`，`doctors: [{ id, name }]`）。
错误：`409` 模板名重复、同模板同星期同一时段（同起止时间）重复、或同医生同星期重叠时段重复（排班冲突）；`422` 时段结束时间早于开始时间、或医生不存在/未开启可在线问诊。

### GET `/schedule-templates/{id}`
模板详情（含 `days`）。权限：`schedule.view`。

### PUT `/schedule-templates/{id}`
编辑模板（`days` 整体替换）。权限：`schedule.edit`。响应 `200`。

### PATCH `/schedule-templates/{id}/status`
停用/启用模板。权限：`schedule.disable`。响应 `200`。

### POST `/schedule-templates/{id}/apply`
将模板应用到日期范围（按周覆盖）。权限：`schedule.edit`。

请求：`{ "start_date": "2026-09-01", "end_date": "2026-09-28", "overwrite": true }`
- `overwrite=true`：清空范围内已有排班并按模板重新生成（覆盖前前端确认，FR-003）
响应 `200`：`{ "applied_days": 28, "conflicts": 0 }`。`applied_days` 为生成的时段数；`overwrite=false` 时 `conflicts` 为跳过的时段数（该日期同一时段已存在、或同医生重叠时段已存在）。

---

## 排班日历 Schedules

### GET `/schedules`
按日期范围查询排班（日历/看板数据）。权限：`schedule.view`。

请求：`?start_date=2026-09-01&end_date=2026-09-30`
响应 `200`：`{ items: [{ id, date, start_time, end_time, source_template_id, status, doctors: [{ id, name }] }], total }`

### POST `/schedules/date/{date}/slots`
在指定日期新增一个排班时段（单日调整：新增，FR-004）。权限：`schedule.edit`。

请求：`{ "start_time": "08:00", "end_time": "12:00", "doctor_ids": [3, 5] }`
响应 `201`：排班时段对象。
错误：`409` 该日期同一时段（同起止时间）已存在、或医生在该日期已有重叠时段（排班冲突）；`422` 结束时间早于开始时间、或医生不存在/未开启可在线问诊。
> 同一起始时间、不同结束时间的时段（不同医生）允许并存，不视为冲突（如 08:00-10:00 王医生 与 08:00-11:00 李医生）。

### PUT `/schedules/slots/{slot_id}`
修改某排班时段（时间与时段内医生整体替换，单日调整：FR-004）。权限：`schedule.edit`。

请求：`{ "start_time": "09:00", "end_time": "13:00", "doctor_ids": [7] }`
响应 `200`：排班时段对象。
错误：同 POST（`404` 时段不存在）。

### DELETE `/schedules/slots/{slot_id}`
删除某排班时段（单日调整：删除时段）。权限：`schedule.edit`。响应 `204`。错误：`404` 时段不存在。

---

## 问诊 Consultations

### GET `/consultations`
分页问诊列表（支持过滤）。权限：`consultation.view`。

请求：`?type=text|video|phone&status=pending|ongoing|finished&doctor_id=&keyword=&page=`
响应 `200`：`{ items: [{ id, type, patient_name, doctor_id, doctor_name, status, appointment_at, unread_count, created_at }], total }`
`unread_count`：对当前医生的未读消息数（FR-018）。

### POST `/consultations`
创建问诊（小程序端消费）。权限：`consultation.create`（小程序端经网关调用）。

请求：
```json
{ "type": "text", "patient_id": 10, "doctor_id": 3 }
{ "type": "phone", "patient_id": 10, "doctor_id": 3, "appointment_at": "2026-09-02T09:30:00" }
{ "type": "video", "patient_id": 10, "doctor_id": 3 }
```
响应 `201`：问诊对象。
错误：`409` 电话预约时间段与医生其他预约重叠（FR-009）；`422` 医生不可在线问诊/非当班可预约。

### GET `/consultations/{id}`
问诊详情（患者信息 + 医生 + 消息列表）。权限：`consultation.view`（医生仅本人数据）。

响应 `200`：`{ id, type, patient: { name, gender, phone }, doctor: { id, name }, status, appointment_at, messages: [{ id, sender, content_type, content, is_read, sent_at }], rating }`

### POST `/consultations/{id}/messages`
发送消息。权限：`consultation.view`（参与方）。

请求：`{ "sender": "doctor", "content_type": "text", "content": "请描述症状" }`
响应 `201`：消息对象。错误：`422` 图片附件缺失/过大。

### POST `/consultations/{id}/read`
将当前用户在该问诊的未读消息标记为已读。权限：`consultation.view`。

响应 `200`：`{ "marked": 3 }`（置为已读的消息数）。

### PATCH `/consultations/{id}/status`
问诊状态流转（FR-011）。权限：`consultation.edit`。

请求：`{ "status": "ongoing" | "finished" }`
响应 `200`：问诊对象。错误：`409` 非法流转（如 finished 前必须 ongoing）。

---

## 医生工作台 Workbench

### GET `/workbench/overview`
当前登录医生工作台概览（本人数据，数据作用域）。认证：任意已认证医生账户。

响应 `200`：
```json
{ "today_schedule": [ { "date", "start_time", "end_time" } ],
  "upcoming_schedule": [ { "date", "start_time", "end_time" } ],
  "pending_consultations": [ { "id", "type", "patient_name", "unread_count", "created_at" } ],
  "phone_appointments_today": [ { "id", "appointment_at", "patient_name" } ],
  "total_unread": 5 }
```

### GET `/workbench/consultations`
当前医生全部问诊列表（分页）。认证：任意已认证医生账户。

请求：`?status=&page=` 响应：同 GET `/consultations`（自动过滤为本人）。

---

## 评分 Ratings

### POST `/consultations/{id}/rating`
患者对已完成问诊评分（小程序端消费）。权限：`consultation.create`。

请求：`{ "score": 5, "comment": "很耐心" }`
响应 `201`：评分对象。
错误：`409` 问诊未完成或已评分（FR-013）。

### GET `/ratings`
分页评分列表（管理/医生查看，FR-014）。权限：`consultation.view`。

请求：`?doctor_id=&score=&page=`
响应 `200`：`{ items: [{ id, consultation_id, patient_name, doctor_name, score, comment, created_at }], total }`

---

## 医生扩展 Doctors（复用既有）

- `POST /doctors` / `PUT /doctors/{id}` 请求体新增 `"can_online": true`（FR-017）
- `GET /doctors/{id}` 响应新增 `can_online`
- **GET `/doctors/available?date=&start_time=&end_time=`**：返回可被预约的医生（`can_online=true`；给 `date` 则过滤该日期有排班的医生，给 `start_time`/`end_time`（须成对）则进一步过滤时段与该窗口重叠的在班医生，去重）；权限：`consultation.create`（小程序端消费）

---

## 保护规则汇总（契约测试必测）

| 场景 | 期望 |
|------|------|
| 同一医生同日重叠时段重复排班（模板内/模板应用/单日） | `409` + 冲突提示（FR-006） |
| 同一日期同一时段（同起止时间）重复（单日新增/模板应用） | `409` + 冲突提示 |
| 同一医生同日重叠时段（含同一起始时间） | `409` + 冲突提示（FR-006） |
| 不同医生同一起始时间、不同结束时间的时段 | 允许（不冲突） |
| 对不可在线问诊的医生排班/预约 | `422`（FR-017） |
| 电话预约时间段与医生其他预约重叠 | `409`（FR-009） |
| 对未完成/已评分的问诊评分 | `409`（FR-013） |
| 工作台访问他人数据 | 仅返回本人数据（数据作用域） |
| 未授权访问排班/问诊模块 | `403`（RBAC） |
