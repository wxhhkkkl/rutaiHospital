# Tasks: 在线问诊模块（排班、问诊、工作台、评分）

**Input**: Design documents from `specs/002-online-consultation/`
**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/api.md

**Tests**: Tests are MANDATORY per the project constitution (TDD principle) - write them FIRST, ensure they FAIL before implementation.

**Organization**: Tasks are grouped by user story (US1-US5) to enable independent implementation and testing.

## Format: `- [ ] [ID] [P?] [Story?] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: US1=排班管理, US2=图文/电话问诊, US3=医生工作台, US4=视频问诊记录, US5=患者评分
- 本功能扩展既有项目：FastAPI backend (`backend/`) + Vue 3 admin (`frontend/`)，复用既有认证/RBAC/审计/脱敏框架

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: 复用既有项目结构；新增本模块共享基础

- [x] T001 Verify existing backend/frontend structure per plan.md (reuse FastAPI `backend/` + Vue `frontend/` and existing pytest/Vitest harness)
- [x] T002 [P] Implement image attachment storage helper (local dir, for consultation messages) in `backend/app/core/storage.py`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: 医生可在线问诊标记 + 新实体/权限 + 迁移，MUST 在所有故事前完成

- [x] T003 [P] Extend Doctor model with `can_online` (FR-017) in `backend/app/models/doctor.py`
- [x] T004 Create online-consultation models (schedule_template, schedule_template_day, schedule, consultation, consultation_message, rating) per data-model.md in `backend/app/models/` + register in `backend/app/models/__init__.py`
- [x] T005 [P] Extend Doctor schema/service/API to expose `can_online` in `backend/app/schemas/__init__.py`, `backend/app/services/doctor_service.py`, `backend/app/api/doctors.py`
- [x] T006 Add `schedule.*` and `consultation.*` permissions to seed in `backend/app/seed.py`
- [x] T007 Apply real-MySQL schema migration: `ALTER TABLE doctor ADD COLUMN can_online TINYINT(1) NOT NULL DEFAULT 0` (new tables auto-created via AUTO_CREATE_TABLES)
- [x] T008 [P] Update doctor contract tests for `can_online` in `backend/tests/contract/test_doctors.py`
- [x] T009 [P] Frontend: doctors page add "可在线问诊" toggle in `frontend/src/views/DoctorsView.vue`
- [x] T010 [P] Frontend: add `schedule`/`consultation` module labels to role permission editor in `frontend/src/components/RolePermissionEditor.vue`

**Checkpoint**: 医生可在线问诊 + 权限就绪，故事实现可开始

---

## Phase 3: User Story 1 - 医生排班管理 (Priority: P1) 🎯 MVP

**Goal**: 管理用户创建周模板、应用到多周（覆盖+确认）、单日调整、日历清晰展示；冲突拦截（FR-002~006）。

**Independent Test**: 创建周一至周日周模板（自定义时段 + 多名医生）→ 应用到未来 4 周 → 日历可见 4 周排班 → 单日调整不影响其他日 → 同医生同日重叠时段重复被拒（SC-001/002/006）。

### Tests for User Story 1 (MANDATORY - TDD per constitution) ✅

- [x] T011 [P] [US1] Contract tests for schedule template + calendar endpoints in `backend/tests/contract/test_schedules.py`
- [x] T012 [P] [US1] Integration tests for scheduling flow (template create, apply/overwrite, day adjust, conflict) in `backend/tests/integration/test_schedules.py`

### Implementation for User Story 1

- [x] T013 [US1] Implement schedule service (template CRUD, apply/overwrite, slot add/edit/delete, `(date,start_time,end_time)` + same-doctor-overlap conflict, write audit via `audit_service`) in `backend/app/services/schedule_service.py`
- [x] T014 [US1] Implement schedule API endpoints (templates + slot endpoints) in `backend/app/api/schedules.py`
- [x] T015 [P] [US1] Implement schedules API client in `frontend/src/api/schedules.ts`
- [x] T016 [US1] Implement per-date schedule slot list (custom time slots + multi-doctor display) in `frontend/src/views/SchedulesView.vue`（原 `ScheduleCalendar.vue` 为死代码，已随本次改动删除）
- [x] T017 [US1] Implement schedule management page + route/menu in `frontend/src/views/SchedulesView.vue`, `frontend/src/router/index.ts`, `frontend/src/views/HomeView.vue`

**Checkpoint**: 排班管理可独立测试（MVP）

---

## Phase 4: User Story 2 - 图文与电话预约问诊处理 (Priority: P1)

**Goal**: 问诊记录管理（三类型共用）、图文消息往来（已读/未读）、电话预约时间段+冲突校验、状态流转（FR-001/008/009/011/018）。

**Independent Test**: 创建图文问诊 → 医生发送回复可见 → 电话预约时间段冲突被拒 → 状态 pending→ongoing→finished 可追溯（SC-004/007/008）。

### Tests for User Story 2 (MANDATORY - TDD per constitution) ✅

- [x] T018 [P] [US2] Contract tests for consultation endpoints (create, messages, read, status) in `backend/tests/contract/test_consultations.py`
- [x] T019 [P] [US2] Integration tests for text/phone consultation flow in `backend/tests/integration/test_consultations.py`

### Implementation for User Story 2

- [x] T020 [US2] Implement consultation service (create, status flow, messages, read/unread, phone time-slot conflict, write audit via `audit_service`) in `backend/app/services/consultation_service.py`
- [x] T021 [US2] Implement consultation API endpoints in `backend/app/api/consultations.py`
- [x] T022 [P] [US2] Implement consultations API client in `frontend/src/api/consultations.ts`
- [x] T023 [US2] Implement chat window component (read/unread badges) in `frontend/src/components/ChatWindow.vue`
- [x] T024 [US2] Implement consultation list/detail page + route/menu in `frontend/src/views/ConsultationsView.vue`, `frontend/src/router/index.ts`, `frontend/src/views/HomeView.vue`

**Checkpoint**: 图文/电话问诊处理可独立测试

---

## Phase 5: User Story 3 - 医生工作台 (Priority: P1)

**Goal**: 医生查看本人排班（今日/未来）+ 当前任务（待处理问诊、电话预约）+ 未读消息数（FR-007/SC-003/008）。

**Independent Test**: 医生登录 → 工作台显示本人排班与待处理任务/未读数 → 仅本人数据（数据作用域）。

### Tests for User Story 3 (MANDATORY - TDD per constitution) ✅

- [x] T025 [P] [US3] Contract tests for workbench endpoints in `backend/tests/contract/test_workbench.py`
- [x] T026 [P] [US3] Integration tests for workbench aggregation + own-data scope in `backend/tests/integration/test_workbench.py`

### Implementation for User Story 3

- [x] T027 [US3] Implement workbench service (aggregate schedule + tasks + unread, own-doctor scope) in `backend/app/services/workbench_service.py`
- [x] T028 [US3] Implement workbench API endpoints in `backend/app/api/workbench.py`
- [x] T029 [US3] Implement workbench page + route/menu in `frontend/src/views/WorkbenchView.vue`, `frontend/src/router/index.ts`, `frontend/src/views/HomeView.vue`

**Checkpoint**: 医生工作台可独立测试

---

## Phase 6: User Story 4 - 视频问诊记录管理 (Priority: P2)

**Goal**: 视频问诊记录管理（type=video）、预留 trtc_room_id、状态可同步（FR-010）。真实 TRTC 会话在小程序端后续实现。

**Independent Test**: 创建视频问诊记录（来自小程序端）→ 管理端可见（类型/医患/状态）→ 状态同步为 finished。

### Tests for User Story 4 (MANDATORY - TDD per constitution) ✅

- [x] T030 [P] [US4] Contract tests for video consultation records (type filter, trtc_room_id, status sync) in `backend/tests/contract/test_video_consultations.py`
- [x] T031 [P] [US4] Integration tests for video consultation record lifecycle in `backend/tests/integration/test_video_consultations.py`

### Implementation for User Story 4

- [x] T032 [US4] Implement video consultation record handling (type=video filter, trtc_room_id field, status-sync endpoint for mini-program) in `backend/app/services/consultation_service.py`, `backend/app/api/consultations.py`
- [x] T033 [US4] Video consultation records view (filter by type=video) in `frontend/src/views/ConsultationsView.vue`

**Checkpoint**: 视频问诊记录管理可独立测试

---

## Phase 7: User Story 5 - 患者评分 (Priority: P2)

**Goal**: 患者对已完成问诊评分（1-5星+评价），一问诊一评分、防重复/防未完成（FR-012/013/014）。

**Independent Test**: 问诊 finished 后患者评分 → 关联显示；未完成/重复评分被拒（SC-005）。

### Tests for User Story 5 (MANDATORY - TDD per constitution) ✅

- [x] T034 [P] [US5] Contract tests for rating endpoints in `backend/tests/contract/test_ratings.py`
- [x] T035 [P] [US5] Integration tests for rating flow (only finished, no duplicates) in `backend/tests/integration/test_ratings.py`

### Implementation for User Story 5

- [x] T036 [US5] Implement rating service + API (create with validations, list ratings) in `backend/app/services/consultation_service.py`, `backend/app/api/consultations.py`
- [x] T037 [US5] Ratings display in consultation detail + ratings list view in `frontend/src/views/RatingsView.vue`, `frontend/src/views/ConsultationsView.vue`

**Checkpoint**: 评分模块可独立测试

---

## Phase 8: Polish & Cross-Cutting Concerns

- [x] T038 [P] Frontend component tests (chat window read/unread, schedule calendar) in `frontend/tests/`
- [x] T039 Security/data-scope validation end-to-end (workbench own-data only, RBAC 403 on schedule/consultation)
- [ ] T040 Run quickstart.md end-to-end validation (migrate → seed → schedule → consult → workbench → rating) — PENDING: backend verified against real MySQL (migration + seed); full browser E2E pending deployment
- [x] T041 Update documentation cross-references in `specs/002-online-consultation/`
- [ ] T042 Performance validation (SC-003 workbench overview <2s, SC-004 message round-trip <2s) — PENDING: functional coverage complete; timing assertions pending real environment

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup - BLOCKS all user stories
- **User Stories (Phase 3-7)**: All depend on Foundational
  - US1/US2 are P1 (can proceed in parallel after Foundational)
  - US3 depends on US2 (workbench aggregates consultations) but its tests can use seeded data
  - US4 reuses consultation model from US2
  - US5 depends on US2 (rating attaches to consultation)
- **Polish (Phase 8)**: Depends on all stories

### User Story Dependencies

- **US1 排班 (P1)**: After Foundational - no deps on other stories
- **US2 问诊 (P1)**: After Foundational - no deps (consultation model created in Foundational)
- **US3 工作台 (P1)**: After Foundational - integrates US1 (schedule) + US2 (consultations); independently testable with seeded data
- **US4 视频记录 (P2)**: After US2 (reuses consultation model)
- **US5 评分 (P2)**: After US2 (attaches to finished consultation)

### Within Each User Story

- Tests MUST be written and FAIL before implementation (TDD)
- Models before services → services before endpoints → frontend last
- Route/menu registration included in the story's page task

### Parallel Opportunities

- Setup/Foundational [P] tasks run in parallel
- US1 and US2 can be developed in parallel after Foundational
- Each story's contract + integration tests run in parallel
- Frontend API clients ([P]) parallel with service work

---

## Parallel Example: User Story 1

```bash
# Tests first (TDD):
Task: "Contract tests for schedules in backend/tests/contract/test_schedules.py"
Task: "Integration tests for scheduling flow in backend/tests/integration/test_schedules.py"

# Then service + client in parallel:
Task: "Schedule service in backend/app/services/schedule_service.py"
Task: "Schedules API client in frontend/src/api/schedules.ts"
```

## Parallel Example: User Story 2

```bash
Task: "Contract tests for consultations in backend/tests/contract/test_consultations.py"
Task: "Integration tests for text/phone flow in backend/tests/integration/test_consultations.py"

Task: "Consultation service in backend/app/services/consultation_service.py"
Task: "Consultations API client in frontend/src/api/consultations.ts"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (doctor.can_online + models + permissions)
3. Complete Phase 3: User Story 1 (排班管理)
4. **STOP and VALIDATE**: 排班模板/应用/单日调整独立可用（SC-001/002/006）
5. Deploy/demo if ready - 排班模块 MVP

### Incremental Delivery

1. Setup + Foundational → 医生可在线问诊 + 权限就绪
2. Add US1 排班 → Test → Deploy/Demo (**MVP**)
3. Add US2 图文/电话问诊 → Test → Deploy/Demo
4. Add US3 医生工作台 → Test → Deploy/Demo（排班+问诊+工作台闭环）
5. Add US4 视频记录 → Test
6. Add US5 评分 → Test → Final
7. Polish（组件测试 + 安全数据作用域 + 端到端）

### Parallel Team Strategy

1. Team completes Setup + Foundational together
2. Once Foundational done:
   - Developer A: US1 排班
   - Developer B: US2 问诊
   - Developer C: 待 US2 后 US3 工作台
3. Stories complete and integrate independently

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story
- Patient-side (create consultation, submit rating) consumed by mini-program per contracts/api.md; backend endpoints implemented now
- Video TRTC session is mini-program scope; this feature only manages records (trtc_room_id reserved)
- Commit after each task or logical group; verify tests fail before implementing (TDD)
