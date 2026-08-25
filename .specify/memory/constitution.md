<!--
  同步影响报告 (Sync Impact Report)
  - Version change: (template, unversioned) → 1.0.0
  - Modified principles: N/A (首次填充, 无既有原则)
  - Added sections: Core Principles ×5、技术与架构约束、开发工作流、Governance
  - Removed sections: N/A
  - Templates requiring updates:
    - ✅ .specify/templates/tasks-template.md (测试任务由"可选"改为"TDD 强制")
    - ⚠ .specify/templates/plan-template.md (无需改动 - Constitution Check 为占位符,由 /speckit-plan 按本宪法填充)
    - ⚠ .specify/templates/spec-template.md (无需改动 - 与新增原则无冲突)
  - Follow-up TODOs: 无
-->

# rutaiHospital 项目宪法 (Constitution)

<!-- 本项目以 TDD 与"澄清驱动"为开发基石。本宪法约束所有 spec / plan / tasks 产物。 -->

## Core Principles

### 一、技术栈 (Technology Stack)

- 后端 MUST 使用 Python + FastAPI,通过 REST API 对外提供服务。
- 管理端 MUST 使用 Vue。
- 小程序端 MUST 使用微信小程序。
- 三个端职责边界清晰:后端提供 API,管理端与小程序端消费 API。
- 未经澄清,不得引入技术栈之外的新框架或重写既定技术选型。

### 二、测试先行 TDD (NON-NEGOTIABLE)

- 所有功能开发 MUST 遵循 TDD:先写失败测试 → 用户批准 → 再实现 → 测试转绿。
- Red-Green-Refactor 循环 MUST 严格执行。
- 未经用户批准,不得跳过测试直接实现。
- 测试 MUST 与功能一同交付。
- 理由: 这是本项目唯一不可协商的原则,是质量与可回归性的保障。

### 三、范围纪律 (Scope Discipline)

- 只实现当前需求,不得主动开展颠覆性重构。
- 不得在实现某需求时顺带引入与本需求无关的架构改动。
- 若发现更优的整体架构,仅记录为建议,不擅自实施。
- 理由: 保证交付节奏可预期,避免范围蔓延。

### 四、重大重构需澄清 (Clarify Before Major Refactoring)

- 涉及重大结构性重构时,MUST 先向用户澄清并取得明确批准后方可执行。
- "重大结构性重构"包括但不限于: 整体架构变动、跨端技术栈更换、核心数据模型重设计、大规模代码迁移。
- 用户未批准前,维持现状、只实现当前需求。

### 五、不猜测 (No Guessing — Ask First)

- 需求不明确时,禁止猜测;MUST 先提问,澄清后再执行。
- 规范 / 计划 / 任务文档中无法确定的信息,MUST 标注 `NEEDS CLARIFICATION` 并列入待澄清问题,不得自行假定。
- 宁可多问一次,不可擅自决定。

## 技术与架构约束 (Technology & Architecture Constraints)

- **后端**: Python + FastAPI,提供 REST API。
- **管理端**: Vue。
- **小程序端**: 微信小程序。
- 各端具体测试框架(如 pytest、vitest 等)在 plan 中确定;不确定时 MUST 标注 NEEDS CLARIFICATION。
- 所有跨端接口契约 MUST 在 `/specs/[feature]/contracts/` 中定义,并由契约测试约束。
- 数据库 / 存储选型未指定前 MUST 标注 NEEDS CLARIFICATION,不得擅自选定。

## 开发工作流 (Development Workflow)

1. **澄清**: 需求不明确 → 提问澄清(宪法原则五)。
2. **规格**: `/speckit-specify` 生成 spec.md,用户故事按优先级排序。
3. **计划**: `/speckit-plan` 生成 plan.md,须通过 Constitution Check 门禁。
4. **任务**: `/speckit-tasks` 生成 tasks.md,按用户故事组织。
5. **实现**: TDD —— 先写测试(红)→ 用户批准 → 实现(绿)→ 重构。
6. **验证**: 每个用户故事独立可测,完成一个故事即验证。
7. **提交**: 每个阶段完成后通过 git 扩展自动提交。
8. **范围外重构**: 发现颠覆性重构机会时,不得实施,须向用户提出澄清。

## Governance

- 本宪法超越其他一切开发实践;所有 spec / plan / tasks 产物 MUST 符合本宪法。
- **修订程序**: 任何修改宪法者 MUST 提交修订说明(改动内容、理由、影响范围),取得用户批准后写入并更新版本号。
- **版本策略**: 遵循语义化版本:
  - MAJOR: 破坏性治理变更(原则删除或重定义)。
  - MINOR: 新增原则或大幅扩展指导。
  - PATCH: 措辞澄清、拼写修正、非语义性优化。
- **合规检查**: 每个功能门禁(Constitution Check)MUST 核对本宪法;违反项须在 plan 的 Complexity Tracking 中说明理由。
- **运行时指导**: 开发时遵循 `CLAUDE.md` 中的运行期指引。

**Version**: 1.0.0 | **Ratified**: 2026-08-24 | **Last Amended**: 2026-08-24
