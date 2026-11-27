# 文序 Wenxu 数据库设计

版本：1.0 ｜ 日期：2026-11-20 ｜ ORM：SQLAlchemy 2 ｜ 迁移：Alembic

## 1. 存储选择

- 默认：SQLite，文件位于项目根目录 `doculab.db`。
- `DATABASE_URL` 支持 PostgreSQL（如 `postgresql+psycopg://user:pass@host/db`）。
- **相对 SQLite 路径统一解析到项目根目录**（`settings.database_url_effective`），保证在不同工作目录启动时使用同一个数据库。
- 迁移命令：`python scripts/init_db.py`（执行 `alembic upgrade head` 并种子化内置模板/主题，幂等，不删除用户数据）。

## 2. 实体关系

```
users 1 ── n projects 1 ── n files
users 1 ── n files
users 1 ── n templates 1 ── n template_versions
files 1 ── n document_analyses
files 1 ── n document_versions (source_file_id / output_file_id)
users 1 ── n chart_specs ── n files (svg_file_id / png_file_id)
users 1 ── n visual_themes
users 1 ── n jobs 1 ── 1 agent_runs (agent_task)
files 1 ── n audit_reports
users 1 ── n diagrams
```

主键均为 32 位十六进制字符串（UUID4 hex）。时间字段存储 UTC。

## 3. 表结构

### users

| 列 | 类型 | 约束 | 说明 |
|---|---|---|---|
| id | String(32) | PK | |
| username | String(64) | unique, index | |
| email | String(255) | `lower(email)` 唯一, index | 登录时规范化并忽略大小写 |
| password_hash | String(255) | 非空 | Argon2id |
| email_verified | Boolean | 非空, default false | 新注册为 false；历史状态保留，不阻止登录 |
| is_disabled | Boolean | 非空, default false | 禁用后拒绝登录与已有会话 |
| created_at / updated_at | DateTime | | |

### projects

| 列 | 类型 | 说明 |
|---|---|---|
| id | String(32) PK | |
| user_id | FK users.id | |
| name | String(200) | |
| project_type | String(50) | thesis / sci / competition / report |
| description | Text | |
| status | String(20) | active / archived |
| created_at / updated_at | DateTime | |

### files

| 列 | 类型 | 说明 |
|---|---|---|
| id | String(32) PK | |
| owner_id | FK users.id | |
| project_id | FK projects.id, nullable | |
| original_name | String(255) | 用户原始文件名（仅元数据） |
| storage_key | String(500) | 系统生成的存储相对路径 |
| mime_type | String(120) | |
| file_size | Integer | 字节 |
| sha256 | String(64) | 内容摘要 |
| source_file_id | FK files.id, nullable | 产物来源（不覆盖原文件） |
| created_at | DateTime | |

### templates / template_versions

templates：`id, owner_id (nullable for builtin), name, category, description, current_version, is_builtin, created_at`。

template_versions：`id, template_id FK, version, rule_config JSON, source_file_id nullable, confidence_report JSON, created_at`。模板编辑每次保存新增版本，历史保留。

### document_analyses

`id, file_id FK, structure JSON, styles JSON, created_at`。

### document_versions

`id, source_file_id FK files, output_file_id FK files, version_number, operation_config JSON, created_at`。

### chart_specs

`id, owner_id, project_id nullable, source_file_id FK, chart_name, chart_type, chart_config JSON, theme_id, svg_file_id, png_file_id, created_at, updated_at`。

### visual_themes

`id, owner_id nullable, name, theme_config JSON, is_builtin, created_at`。

### jobs

| 列 | 类型 | 说明 |
|---|---|---|
| id | String(32) PK | |
| user_id | FK users.id | |
| project_id | FK projects.id, nullable | |
| job_type | String(50) | format_apply / chart_generate / table_convert / audit_run / agent_task |
| status | String(30) | CREATED/QUEUED/RUNNING/WAITING_CONFIRMATION/SUCCEEDED/FAILED/CANCELLED |
| progress | Integer | 0–100 |
| input_data | JSON | 任务输入 |
| result_data | JSON | 任务输出 |
| error_message | Text | 失败原因 |
| retry_count | Integer | |
| created_at / started_at / completed_at | DateTime | |

### agent_runs

`id, job_id FK jobs (unique), user_instruction, execution_plan JSON, model_name, status, events JSON, created_at`。

### audit_reports

`id, file_id FK, owner_id FK, audit_type, issue_count, issue_details JSON, created_at`。

issue_details 中每个问题包含修复状态、修复文件 ID 与修复方案，支持在原报告上叠加修复记录。

### diagrams

`id, owner_id, project_id nullable, name, graph_data JSON, created_at, updated_at`。

## 4. 索引与完整性

- users.username 唯一索引；users.email 使用 `lower(email)` 唯一索引；
- 外键均建立索引（SQLite 默认不强制外键，业务层通过归属校验保证隔离）；
- 原子任务领取依赖 `UPDATE ... WHERE status='QUEUED'` 的影响行数；
- JSON 字段在 SQLite 中以 TEXT 存储，SQLAlchemy `JSON` 类型自动序列化。

## 5. 迁移

初始迁移：`backend/migrations/versions/ba5ad32ffde7_initial_schema.py`。认证增量迁移：`c3f8a1d2e6b7_add_real_email_auth.py`；禁用账号增量迁移：`d4e7f8a9b0c1_add_user_disabled_flag.py`，仅添加字段，不重建用户表。

```bash
cd DocuLab
backend/.venv/Scripts/python.exe scripts/init_db.py          # upgrade + seed
cd backend && .venv/Scripts/python.exe -m alembic revision --autogenerate -m "change"   # 新迁移
```

## 6. 数据安全与保留

- 删除项目时会检查进行中的任务；被图表/文档版本引用的文件拒绝删除；
- 原文件永不被覆盖，处理结果以新文件与新版本记录保存；
- 用户删除仅作用于自己的资源；
- 数据库文件与 `storage/` 已在 `.gitignore` 中排除，不会随源码分发。