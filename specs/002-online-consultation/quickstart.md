# Quickstart: 在线问诊模块（排班、问诊、工作台、评分）

**Branch**: `002-online-consultation` | **Date**: 2026-08-25
本功能扩展既有后台系统（backend/ + frontend/），运行方式与既有项目一致。

## 前置条件

- 既有 backend/.venv 与 frontend/node_modules 已就绪（见 `specs/001-rbac-role-management/quickstart.md`）
- 远程 MySQL `rthospital` 可访问

## 1. 数据库迁移（新增表 + 医生扩展字段）

新增表（`schedule_template`、`schedule_template_day`、`schedule`、`consultation`、`consultation_message`、`rating`）由 `AUTO_CREATE_TABLES=true` 在启动时自动创建。

既有 `doctor` 表需新增 `can_online` 字段（`create_all` 不会改动已存在的表），需手动 ALTER：

```sql
ALTER TABLE doctor ADD COLUMN can_online TINYINT(1) NOT NULL DEFAULT 0;
```

> 生产环境建议改用 Alembic 管理（待后续配置）。

## 2. 启动（复用既有脚本）

```bash
# 后端（自动建表 + 种子，种子会注册 schedule.* / consultation.* 权限）
cd backend && start-backend.bat   # Windows
# 或 ./start-backend.sh

# 前端
cd frontend && start-frontend.bat # Windows
# 或 ./start-frontend.sh
```

## 3. 使用流程

1. 管理端「医生管理」把若干医生设为 **可在线问诊**（`can_online`）
2. 管理端「排班管理」：创建**周模板**（周一至周日上/下午指定医生）→ 应用到未来多周 → 单日调整
3. 小程序端（后续）患者选择当班医生发起图文/视频/电话问诊
4. 医生「工作台」查看本人排班、待处理问诊（含未读数）、当日电话预约
5. 问诊完成后患者评分；管理端可查看评分

## 4. 测试（TDD 强制）

```bash
cd backend && .venv/Scripts/python.exe -m pytest   # 排班/问诊/工作台/评分 契约+集成测试
cd frontend && npm run test                        # 前端组件测试
```

## 5. 已知约束

- 患者侧（创建问诊、评分）由小程序端消费本契约 API；本期小程序未实现
- 视频问诊会话经腾讯 TRTC 在小程序端后续实现；本期仅管理记录（`trtc_room_id` 预留）
- 图文图片附件本期以本地文件存储（上传接口实现阶段确定）；TRTC/OSS 等外部服务留待小程序端接入
