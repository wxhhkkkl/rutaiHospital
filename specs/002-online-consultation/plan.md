# Implementation Plan: 在线问诊模块（排班、问诊、工作台、评分）

**Branch**: `002-online-consultation` | **Date**: 2026-08-25 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `specs/002-online-consultation/spec.md`

## Summary

本功能为医院后台系统新增在线问诊模块：三种问诊形式（图文/视频/电话预约），医生排班（一周模板应用到多周、单日调整、日历/看板清晰展示），医生工作台（本人排班 + 当前任务 + 未读消息数），患者评分。扩展既有 FastAPI + Vue 3 架构：新增排班/问诊/消息/评分实体与 API，管理端排班日历页 + 医生工作台页。患者侧（发起问诊、选择医生、评分提交）在微信小程序端；视频会话经腾讯 TRTC 在小程序端后续实现，本期仅管理记录并预留会话标识。

## Technical Context

**Language/Version**: Python 3.11 (backend)；Vue 3 (admin frontend)  
**Primary Dependencies**: FastAPI、SQLAlchemy 2.0、PyMySQL、bcrypt、PyJWT（既有）；Vue 3、Element Plus、Pinia、Vue Router、Axios（既有）；新增：附件本地存储（本地目录），TRTC 仅预留字段  
**Storage**: MySQL `rthospital`（既有，远程）  
**Testing**: pytest + httpx (backend)；Vitest (frontend)  
**Target Platform**: Linux server (backend API)；现代浏览器 (admin web)  
**Project Type**: 扩展既有 web-service (FastAPI) + web-application (Vue admin)  
**Performance Goals**: 医生工作台 2 秒内展示当日排班与待处理任务（SC-003）；图文消息发送后 2 秒内对方可见（SC-004）  
**Constraints**: 患者侧与视频会话在小程序端（TRTC）；本期管理端管理记录；排班为自定义起止时间的时段、一时段可多名医生、不同医生时段可重叠、同医生同日不可重叠时段；问诊由患者选择医生发起  
**Scale/Scope**: 中大型医院在线问诊（每日图文/电话/视频问诊数十至数百量级）

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| # | Constitution Gate | Status | Notes |
|---|-------------------|--------|-------|
| 1 | 技术栈：后端 Python + FastAPI、管理端 Vue | PASS | 扩展既有 FastAPI + Vue 3 |
| 2 | TDD 强制（Red-Green-Refactor） | PASS | tasks.md 中所有功能任务以失败测试起步 |
| 3 | 范围纪律：只实现当前需求 | PASS | 仅在线问诊模块；患者侧与视频会话（TRTC）明确归小程序端 |
| 4 | 重大重构需澄清 | PASS | 扩展既有架构，无重构既有模块 |
| 5 | 不猜测：未知项标注 NEEDS CLARIFICATION | PASS | 技术未知项在 research.md 中决策并记录备选 |
| 6 | 跨端契约在 contracts/ 定义并由契约测试约束 | PASS | contracts/ 定义排班/问诊/工作台/评分 API 契约 |

## Project Structure

### Documentation (this feature)

```text
specs/002-online-consultation/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (extends existing `backend/` + `frontend/`)

```text
backend/app/
├── models/
│   ├── schedule_template.py       # 周排班模板 + 模板日（时段 + 多名医生）
│   ├── schedule.py                # 具体排班时段 + 时段医生（schedule_doctor）
│   ├── consultation.py            # 问诊（图文/视频/电话）
│   ├── consultation_message.py    # 问诊消息（已读/未读）
│   └── rating.py                  # 患者评分
├── services/
│   ├── schedule_service.py        # 模板 CRUD、应用、时段增删改、重叠冲突校验
│   ├── consultation_service.py    # 问诊 CRUD、状态流转、消息、未读数
│   └── workbench_service.py       # 医生工作台聚合（排班 + 任务 + 未读数）
├── api/
│   ├── schedules.py               # 排班/模板/日历 API
│   ├── consultations.py           # 问诊/消息/评分 API
│   └── workbench.py               # 医生工作台 API
└── seed.py                        # 追加 schedule.* / consultation.* 权限

frontend/src/
├── views/
│   ├── SchedulesView.vue          # 排班日历（模板管理、应用、时段调整）
│   ├── ConsultationsView.vue      # 问诊列表/详情（图文对话、电话预约、视频记录、评分）
│   └── WorkbenchView.vue          # 医生工作台（本人排班 + 当前任务 + 未读）
├── api/
│   ├── schedules.ts               # 排班/模板 API 客户端
│   ├── consultations.ts           # 问诊/消息/评分 API 客户端
│   └── workbench.ts               # 工作台 API 客户端
└── components/
    └── ChatWindow.vue             # 图文问诊对话组件（已读/未读）
```

**Structure Decision**: 扩展既有 Web 应用结构（backend/ + frontend/），在既有 `models/services/api` 与 `views/api/components` 下新增在线问诊相关文件，复用既有认证、RBAC 守卫、审计与脱敏框架。医生"可在线问诊"标记扩展现有 Doctor 实体。

## Complexity Tracking

> 无宪法违反项，此表留空。
