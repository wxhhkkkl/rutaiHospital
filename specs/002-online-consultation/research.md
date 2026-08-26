# Research: 在线问诊模块（排班、问诊、工作台、评分）

**Date**: 2026-08-25 | **Branch**: `002-online-consultation`
**Purpose**: 解析 plan.md Technical Context 的技术决策点，为 Phase 1 设计提供依据。遵循宪法（FastAPI + Vue、TDD、范围纪律）。

---

## 1. 排班数据模型

**Decision**: 四表模型——`schedule_template`（周模板）+ `schedule_template_day`（模板日：星期×起止时间）+ `schedule_template_day_doctor`（模板日医生关联）+ `schedule`（具体日期×起止时间）+ `schedule_doctor`（时段医生关联）。应用模板时按周生成/覆盖 `schedule` 与 `schedule_doctor`；单日调整直接改 `schedule`/`schedule_doctor`。

**Rationale**:
- 模板与具体排班分离：模板可复用、应用到多周（FR-003），具体排班独立可调整（FR-004）。
- `schedule` 以 `(date, start_time, end_time)` 唯一约束保证"同日期同一时段（同起止时间）唯一"；`schedule_doctor` 关联表支撑"一时段多名医生"；同一医生同日重叠时段在 service 层校验（FR-006）；同一起始时间、不同结束时间的时段（不同医生）允许并存。
- 模板应用覆盖整个范围（澄清 Q2）：`apply` 先删范围内 `schedule`（含 `schedule_doctor`）再按模板插入，前端覆盖前确认。

**Alternatives considered**:
- 单表直接复制模板内容到每个日期：调整单日会失去"来自模板"的溯源，且模板编辑不生效到已应用周。
- 日历事件式存储（如 fullcalendar 事件表）：复杂且与"班次模板"概念不匹配。
- 每时段一行一名医生（去关联表）：时段增删改需改多行，且"时段本身"与"时段内医生"耦合，关联表更清晰。

## 2. 时段定义

**Decision**: 时段为自定义起止时间（`Time` 列落库，接口序列化 `"HH:MM"`）；一个时段可安排多名医生（`schedule_doctor` / `schedule_template_day_doctor` 关联表）；不同医生的时段可重叠（含同一起始时间、不同结束时间，如 08:00-10:00 与 08:00-11:00）；同一医生在同一天不可被安排在重叠时段（409 冲突，半开区间 `[start, end)` 判定，相邻时段不冲突）。唯一约束为 `(date, start_time, end_time)`，仅拒绝完全相同的时段；同一起始时间不视为冲突。

**Rationale**: 满足"一个时段多名医生"与"灵活时段"需求；自定义起止时间使排班不受上/下午两档限制；重叠判定统一收敛到 service 层，模板内、模板应用、单日调整复用同一规则。

**Alternatives considered**: 固定上/下午枚举 + 一班次一医生（v1 曾采用，需求已改为灵活时段 + 多名医生，否决）：粒度不足，无法表达任意时段，也无法并列多名医生。

## 3. 问诊数据模型

**Decision**: 单一 `consultation` 实体承载三种类型（`type`: text/video/phone），以 `status`（pending/ongoing/finished）流转；`consultation_message` 存图文往来；`rating` 一对一关联。

**Rationale**:
- 三类型共用生命周期（FR-011）与分配逻辑，单表便于统一管理；电话预约在 `consultation` 上增加 `appointment_at`（具体时间段，澄清 Q3）；视频预留 `trtc_room_id`（FR-010）。
- `consultation_message` 记录发送方/内容类型/已读，支撑图文对话与未读数（FR-018）。
- `rating` 以 `consultation_id` 唯一约束实现"一问诊一评分"，校验"已完成"后才可评分（FR-012/013）。

**Alternatives considered**: 每类型独立表：重复状态逻辑与查询逻辑，单表更简洁。

## 4. 电话预约时间段与冲突校验

**Decision**: 电话预约存 `appointment_at`（具体时间段）与 `appointment_duration`（默认 30 分钟）；校验同一医生同一日期时间段不重叠（FR-009）。

**Rationale**: 具体时间段是预约可执行的前提；重叠校验通过"同医生、同日期、时间段相交"查询实现，拒绝冲突预约（边界场景）。

**Alternatives considered**: 仅存日期：无法防冲突，无法明确"何时打电话"，否决。

## 5. 消息已读/未读与工作台未读数

**Decision**: `consultation_message.is_read` + `read_at`；打开问诊时把该问诊中"对当前医生未读"的消息批量置为已读；工作台未读数 = 当前医生待处理问诊的未读消息总和（FR-018/SC-008）。

**Rationale**: 消息级已读最精确；"打开即已读"是标准会话行为；未读数聚合查询简单、可被契约测试验证。

**Alternatives considered**: 问诊级已读（澄清时已否决）；实时推送（WebSocket）为 v2 增强，本期以轮询/刷新加载。

## 6. 医生"可在线问诊"标记

**Decision**: 扩展既有 `Doctor` 实体，新增 `can_online` 布尔字段（默认 false）；仅 `can_online=true` 的医生可被排班与患者预约（FR-017）。

**Rationale**: 与既有医生管理无缝衔接；排班与可预约医生列表均过滤 `can_online=true`。

**Alternatives considered**: 独立"在线医生"表：冗余且增加维护成本。

## 7. 医生工作台聚合

**Decision**: `workbench_service` 聚合当前登录医生（通过其关联的 doctor 记录/账户）的：今日与未来排班、待处理图文问诊（含未读数）、当日电话预约、视频问诊记录。

**Rationale**: 工作台是聚合视图（FR-007/SC-003），一次接口返回全部概览，前端无需多次请求；权限为数据作用域（仅本人数据），在 service 层以当前医生强制过滤。

**Alternatives considered**: 前端多次调用不同接口拼接：增加请求数与耦合，聚合接口更佳。

## 8. 患者侧边界（小程序端消费）

**Decision**: 问诊创建与评分提交 API（`POST /consultations`、`POST /consultations/{id}/rating`）由小程序端后续消费；本期后端实现这些接口并纳入契约测试，管理端仅展示与管理记录。

**Rationale**: 与 spec 范围一致（患者侧在小程序）；提前定义契约使两端可并行开发；管理端复用同一数据。

**Alternatives considered**: 本期不实现创建/评分接口：契约缺失，后续小程序对接需返工。

## 9. 权限模块

**Decision**: 新增两个 RBAC 模块：`schedule`（view/create/edit/disable）与 `consultation`（view/create/edit/disable）；医生工作台为登录医生本人的数据作用域视图（角色不限，强制本人过滤）。

**Rationale**: 与既有"模块×操作"权限模型一致；排班管理归管理端，问诊处理归具备问诊权限的角色，工作台按数据作用域保护。

**Alternatives considered**: 单一 `online` 模块：权限粒度不足（无法区分排班与问诊权限）。
