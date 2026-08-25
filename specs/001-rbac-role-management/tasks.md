# Tasks: 后台管理 RBAC 角色管理（含医生与患者管理）

**Input**: Design documents from `specs/001-rbac-role-management/`
**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/api.md

**Tests**: Tests are MANDATORY per the project constitution (TDD principle) - write them FIRST, ensure they FAIL before implementation.

**Organization**: Tasks are grouped by user story (US1-US4) to enable independent implementation and testing of each story.

## Format: `- [ ] [ID] [P?] [Story?] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: US1=角色与权限管理, US2=账户管理, US3=医生管理, US4=患者管理
- Tech stack per plan.md: FastAPI backend (`backend/`) + Vue 3 admin (`frontend/`)

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and basic structure

- [x] T001 Initialize backend project structure per plan.md (`backend/`, `backend/app/`, `backend/tests/`)
- [x] T002 Initialize frontend project (Vue 3 + Vite) structure per plan.md (`frontend/`, `frontend/src/`, `frontend/tests/`)
- [x] T003 [P] Configure backend dependencies + env template in `backend/requirements.txt`, `backend/.env.example`
- [x] T004 [P] Configure frontend dependencies + Vite dev proxy in `frontend/package.json`, `frontend/vite.config.ts`
- [x] T005 [P] Configure backend linting/formatting (ruff) in `backend/pyproject.toml`
- [x] T006 [P] Configure frontend linting/formatting (eslint/prettier) in `frontend/eslint.config.js`, `frontend/.prettierrc`
- [x] T007 [P] Set up backend test harness (pytest + httpx) in `backend/tests/`
- [x] T008 [P] Set up frontend test harness (Vitest + Vue Test Utils) in `frontend/tests/`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure that MUST be complete before ANY user story can be implemented

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [x] T009 [P] Create SQLAlchemy Base + session dependency in `backend/app/core/db.py`
- [x] T010 [P] Create app config/env loading (MySQL rthospital, JWT secret) in `backend/app/core/config.py`
- [x] T011 [P] Create core models (sys_user, sys_role, sys_permission, sys_user_role, sys_role_permission, audit_log) in `backend/app/models/`
- [x] T012 Generate initial Alembic migration for core tables
- [x] T013 [P] Implement password hashing + policy (bcrypt; ≥8 letters+digits; lockout after 5 fails for 15 min) in `backend/app/core/security.py`
- [x] T014 [P] Implement JWT auth (token create/verify, current_user dependency) in `backend/app/core/auth.py`
- [x] T015 [P] Implement RBAC permission guard (module × action dependency per contracts/api.md) in `backend/app/core/permissions.py`
- [x] T016 [P] Implement audit log service (same-transaction write per research §4) in `backend/app/services/audit_service.py`
- [x] T017 [P] Implement sensitive-field masking utility (phone/id_card_no/medical_record_no) in `backend/app/core/masking.py`
- [x] T018 Implement seed script (permission registry + default system admin role `full` + admin account `must_change_password`) in `backend/app/seed.py`
- [x] T019 Implement auth API endpoints (POST /auth/login, GET /auth/me, POST /auth/change-password) in `backend/app/api/auth.py`
- [x] T020 [P] Contract tests for auth endpoints (login, me, change-password, FR-015/016) in `backend/tests/contract/test_auth.py`
- [x] T021 [P] Integration tests for login flow (FR-014/015/016) in `backend/tests/integration/test_auth.py`
- [x] T022 [P] Frontend axios client + auth interceptor (401→login) in `frontend/src/api/client.ts`
- [x] T023 [P] Frontend auth store + router guard in `frontend/src/stores/auth.ts`, `frontend/src/router/`
- [x] T024 Login + change-password views in `frontend/src/views/LoginView.vue`, `frontend/src/views/ChangePasswordView.vue`

**Checkpoint**: Foundation ready - user story implementation can now begin in parallel

---

## Phase 3: User Story 1 - 角色与权限管理 (Priority: P1) 🎯 MVP

**Goal**: 系统管理员可创建/查看/编辑/停用角色，按「模块 × 操作」分配权限；内置系统管理员角色受保护（FR-002）。

**Independent Test**: 管理员创建"门诊医生"角色并分配 `patient.view` 权限 → 角色出现在列表、权限生效；对内置系统管理员角色的删除/停用/降权被拒绝（SC-002）。

### Tests for User Story 1 (MANDATORY - TDD per constitution) ✅

- [x] T025 [P] [US1] Contract tests for role endpoints (GET/POST/PUT/PATCH, is_system protection, duplicates) in `backend/tests/contract/test_roles.py`
- [x] T026 [P] [US1] Integration tests for role management flow (permission assignment, disable-with-users-confirm) in `backend/tests/integration/test_roles.py`

### Implementation for User Story 1

- [x] T027 [P] [US1] Implement permission registry + list service (GET /permissions per contracts) in `backend/app/services/permission_service.py`
- [x] T028 [P] [US1] Implement role CRUD service (create/list/get/update/disable, is_system protection, duplicate name/code, role-permission assignment) in `backend/app/services/role_service.py`
- [x] T029 [US1] Implement role API endpoints in `backend/app/api/roles.py`
- [x] T030 [P] [US1] Implement roles API client in `frontend/src/api/roles.ts`
- [x] T031 [US1] Implement role permission editor component in `frontend/src/components/RolePermissionEditor.vue`
- [x] T032 [US1] Implement roles page (list/create/edit/disable) in `frontend/src/views/RolesView.vue`

**Checkpoint**: At this point, User Story 1 should be fully functional and testable independently (MVP)

---

## Phase 4: User Story 2 - 用户账户管理与角色分配 (Priority: P1)

**Goal**: 系统管理员可创建/查看/编辑/停用账户并分配角色；内置系统管理员账户受保护（FR-005），至少保留一个系统管理账户（FR-009）。

**Independent Test**: 管理员创建"挂号员"账户并分配患者相关角色 → 该账户登录后仅可访问被授权模块（SC-003）；内置管理员账户不可删除/停用/解除角色。

### Tests for User Story 2 (MANDATORY - TDD per constitution) ✅

- [x] T033 [P] [US2] Contract tests for user endpoints (CRUD, role assignment, reset-password, FR-005/009 protections) in `backend/tests/contract/test_users.py`
- [x] T034 [P] [US2] Integration tests for account + role assignment flow (last-admin guard, immediate permission change) in `backend/tests/integration/test_users.py`

### Implementation for User Story 2

- [x] T035 [P] [US2] Implement user CRUD service (create/list/get/update/disable, role assignment, is_system protection, last-admin guard, reset-password) in `backend/app/services/user_service.py`
- [x] T036 [US2] Implement user API endpoints in `backend/app/api/users.py`
- [x] T037 [P] [US2] Implement users API client in `frontend/src/api/users.ts`
- [x] T038 [US2] Implement users page (list/create/edit/disable/reset-password/role assignment) in `frontend/src/views/UsersView.vue`

**Checkpoint**: At this point, User Stories 1 AND 2 should both work independently

---

## Phase 5: User Story 3 - 医生管理 (Priority: P2)

**Goal**: 系统管理员可新增/查看/编辑/停用医生档案（必填：姓名、科室），执业证号唯一（FR-007）。

**Independent Test**: 管理员新增医生并填写必填信息 → 档案出现在列表、可编辑；缺少必填字段被拒；执业证号重复提示确认；无 `doctor.view` 权限账户访问被拒。

### Tests for User Story 3 (MANDATORY - TDD per constitution) ✅

- [x] T039 [P] [US3] Contract tests for doctor endpoints in `backend/tests/contract/test_doctors.py`
- [x] T040 [P] [US3] Integration tests for doctor management (required fields, license dup, disable, pagination/search) in `backend/tests/integration/test_doctors.py`

### Implementation for User Story 3

- [x] T041 [P] [US3] Create doctor model in `backend/app/models/doctor.py`
- [x] T042 [US3] Generate Alembic migration for doctor table
- [x] T043 [US3] Implement doctor service (CRUD, license uniqueness, disable, pagination/search FR-019) in `backend/app/services/doctor_service.py`
- [x] T044 [US3] Implement doctor API endpoints in `backend/app/api/doctors.py`
- [x] T045 [P] [US3] Implement doctors API client in `frontend/src/api/doctors.ts`
- [x] T046 [US3] Implement doctors page in `frontend/src/views/DoctorsView.vue`

**Checkpoint**: At this point, User Stories 1-3 should all work independently

---

## Phase 6: User Story 4 - 患者管理 (Priority: P2)

**Goal**: 系统管理员可新增/查看/编辑/停用患者档案（必填：姓名），证件号/病历号唯一；敏感字段按角色可见级别脱敏（FR-008, FR-017）。

**Independent Test**: 管理员新增患者 → 档案出现在列表；`masked` 角色看到打码证件号/电话/病历号且无法获取原始值（SC-010），`full` 角色看到完整信息。

### Tests for User Story 4 (MANDATORY - TDD per constitution) ✅

- [x] T047 [P] [US4] Contract tests for patient endpoints (incl. masking per role) in `backend/tests/contract/test_patients.py`
- [x] T048 [P] [US4] Integration tests for patient management + masking (FR-017, SC-010) in `backend/tests/integration/test_patients.py`

### Implementation for User Story 4

- [x] T049 [P] [US4] Create patient model in `backend/app/models/patient.py`
- [x] T050 [US4] Generate Alembic migration for patient table
- [x] T051 [US4] Implement patient service (CRUD, uniqueness, disable, masking application per role, pagination/search FR-019) in `backend/app/services/patient_service.py`
- [x] T052 [US4] Implement patient API endpoints in `backend/app/api/patients.py`
- [x] T053 [P] [US4] Implement patients API client in `frontend/src/api/patients.ts`
- [x] T054 [US4] Implement patients page (masked display) in `frontend/src/views/PatientsView.vue`

**Checkpoint**: All user stories should now be independently functional

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Improvements that affect multiple user stories

- [x] T055 Implement audit-log query endpoint + service (GET /api/v1/audit-logs, `audit.view` per FR-018) in `backend/app/api/audit.py`
- [x] T056 [P] Contract tests for audit-log query in `backend/tests/contract/test_audit.py`
- [x] T057 Implement audit logs page (time/module/actor filters) in `frontend/src/views/AuditView.vue`
- [x] T058 [P] Frontend component tests (masking display, role permission editor) in `frontend/tests/`
- [ ] T059 Performance validation for pagination/search at medium scale, dual scope (SC-004/SC-011) — PENDING: list endpoints with pagination/search implemented & functionally tested; full-scale load test (≤100k patients) requires real environment
- [x] T060 Security hardening pass (verify SC-002/003/008/009/010 end-to-end)
- [ ] T061 Run quickstart.md end-to-end validation (setup → migrate → seed → login → each story) — PENDING: validated via in-memory SQLite + TestClient; full E2E against remote MySQL rthospital + browser pending deployment
- [x] T062 Update documentation cross-references (plan/spec/data-model/contracts in `specs/001-rbac-role-management/`)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories
- **User Stories (Phase 3-6)**: All depend on Foundational phase completion
  - User stories can then proceed in parallel (if staffed) or sequentially (P1 → P2)
- **Polish (Phase 7)**: Depends on all user stories being complete

### User Story Dependencies

- **User Story 1 (P1)**: Can start after Foundational - No dependencies on other stories
- **User Story 2 (P1)**: Can start after Foundational - May integrate with US1 (role list for assignment) but independently testable (roles created via API in test setup)
- **User Story 3 (P2)**: Can start after Foundational - Independent of US1/US2 (except permission `doctor.*` assigned via US1)
- **User Story 4 (P2)**: Can start after Foundational - Independent (except permission `patient.*` and masking level via US1 role config)

### Within Each User Story

- Tests MUST be written and FAIL before implementation (TDD per constitution)
- Models before services → services before endpoints → frontend last
- Story complete before moving to next priority

### Parallel Opportunities

- Setup tasks marked [P] run in parallel
- Foundational tasks marked [P] run in parallel (T009-T011, T013-T017, T020-T023)
- Tests within each story ([P]) run in parallel
- Models/services within a story ([P]) run in parallel
- Different user stories can be worked in parallel by different implementers after Foundational

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together (TDD - must fail first):
Task: "Contract tests for role endpoints in backend/tests/contract/test_roles.py"
Task: "Integration tests for role management flow in backend/tests/integration/test_roles.py"

# Launch all service/model tasks together:
Task: "Permission registry + list service in backend/app/services/permission_service.py"
Task: "Role CRUD service in backend/app/services/role_service.py"
```

## Parallel Example: User Story 4

```bash
# Launch tests first:
Task: "Contract tests for patient endpoints in backend/tests/contract/test_patients.py"
Task: "Integration tests for patient masking in backend/tests/integration/test_patients.py"

# Then models + client in parallel:
Task: "Create patient model in backend/app/models/patient.py"
Task: "Implement patients API client in frontend/src/api/patients.ts"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL - blocks all stories)
3. Complete Phase 3: User Story 1 (角色与权限管理)
4. **STOP and VALIDATE**: Test User Story 1 independently (T025/T026 + SC-002)
5. Deploy/demo if ready - RBAC 角色管理 MVP 已可演示

### Incremental Delivery

1. Complete Setup + Foundational → Foundation ready (登录 + RBAC 守卫 + 审计 + 种子)
2. Add User Story 1 (角色) → Test independently → Deploy/Demo (**MVP**)
3. Add User Story 2 (账户) → Test independently → Deploy/Demo (RBAC 闭环)
4. Add User Story 3 (医生) → Test independently → Deploy/Demo
5. Add User Story 4 (患者) → Test independently → Deploy/Demo
6. Polish (审计查询页 + 性能 + 安全加固) → Final

### Parallel Team Strategy

1. Team completes Setup + Foundational together
2. Once Foundational is done:
   - Developer A: User Story 1 (角色)
   - Developer B: User Story 2 (账户)
   - Developer C: User Story 3 or 4 (医生/患者)
3. Stories complete and integrate independently

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Each user story is independently completable and testable
- Verify tests fail before implementing (TDD)
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently
- Audit logging is foundational (write) and cross-cutting (query in Phase 7)
