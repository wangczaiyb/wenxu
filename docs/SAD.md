# 文序 Wenxu 系统架构设计（SAD）

版本：1.0 ｜ 日期：2026-11-20

## 1. 总体架构

```
┌──────────────────────────────────────────────────────────────┐
│                       浏览器（Vue 3 SPA）                     │
│  Element Plus · Pinia · Router · Axios · ECharts · Vue Flow  │
└──────────────────────────┬───────────────────────────────────┘
                           │ /api/v1 (HttpOnly Cookie / Bearer)
┌──────────────────────────▼───────────────────────────────────┐
│                        FastAPI 应用                           │
│  中间件：CORS · Request-ID                                    │
│  统一响应：{success, code, message, data, request_id}         │
│  异常：AppError / ValidationError / 500 兜底                   │
│                                                              │
│  API 层（12 组路由）                                          │
│   auth projects files documents templates charts tables      │
│   audits agents diagrams dashboard jobs                      │
│                                                              │
│  业务引擎                    Agent 子系统                    │
│   document/ OOXML            planner（确定性 + 可选 LLM）     │
│   visual/  Matplotlib        orchestrator（计划执行/事件）    │
│   table/   三线表            tools/registry（9 个工具）       │
│   audit/   质量检查          llm/adapter（服务端密钥）        │
│   data/    数据画像                                           │
│                                                              │
│  任务系统：数据库持久化 Job + 原子领取 + 单 Worker             │
│  存储：本地文件（原文件/产物分区、ZIP 校验、路径防护）          │
└───────────────┬──────────────────────────┬───────────────────┘
                │                          │
        SQLite / PostgreSQL         storage/ 文件目录
        （SQLAlchemy 2 + Alembic）  originals/ processed/ charts/
```

## 2. 关键设计

### 2.1 统一响应与错误

所有业务响应使用统一信封，前端拦截器统一解包并弹错：

```json
{ "success": true, "code": 0, "message": "解析完成", "data": {...}, "request_id": "req_xxx" }
```

`AppError(message, code, http_status)` 及子类（404/403/401/422）由全局处理器转换；未处理异常统一 500 并记录日志，不泄露堆栈给客户端。

### 2.2 认证与隔离

- 密码使用 Argon2id 哈希；注册无需 SMTP，邮箱验证状态不阻止登录；
- JWT HS256，优先读取 HttpOnly Cookie `doculab_token`（SameSite=Lax，生产 Secure），同时支持 Bearer；
- 登录、注册和受保护请求均检查账号禁用状态；邮箱通过 `lower(email)` 唯一索引保证大小写不重复；
- 邮件验证码仅用于找回密码，服务端保存 HMAC 摘要并在重置后撤销全部旧会话；
- 所有资源 API 校验 owner：项目、文件、图表、报告、流程图、模板（内置模板只读）；
- 任务查询校验 job.user_id。

### 2.3 文件存储安全

`infrastructure/storage/local.py`：

- 扩展名白名单：`.docx`、`.csv`、`.xlsx`；
- DOCX / XLSX 必须为合法 ZIP，并检查必要的 OOXML 部件；
- 压缩炸弹：解压比上限约 200×、解压总量上限 500MB；
- 存储键由系统生成（UUID + 子目录），用户文件名只作为元数据；
- `resolve_key` 拒绝绝对路径与 `..`；
- 原文件永不覆盖，所有产物为新文件（`originals/`、`processed/`、`charts/` 等子目录）。

### 2.4 任务系统

- 任务持久化于数据库，状态：CREATED / QUEUED / RUNNING / WAITING_CONFIRMATION / SUCCEEDED / FAILED / CANCELLED；
- Worker 通过 `UPDATE jobs SET status='RUNNING' WHERE id=? AND status='QUEUED'` 并检查影响行数实现原子领取；
- 默认 `WORKER_IN_PROCESS=true` 在应用生命周期内启动单线程 Worker；也可运行 `python -m app.workers.runner` 独立执行；
- 任务输入/输出均为 JSON；前端创建任务后轮询 `GET /jobs/{id}`，助手任务另轮询事件接口；
- 失败任务可重试（FAILED/CANCELLED），排队或待确认任务可取消。

### 2.5 文档工程引擎（核心）

**解析**（`engines/document/parser.py`）

- 逐段读取 `w:p` / `w:tbl`，提取 `w:pPr`、`w:rPr`；
- `StyleResolver` 按 Word 语义解析有效样式：docDefaults → 默认段落样式（w:default）→ basedOn 链 → 段落直接 pPr → 直接 rPr；
- 单位严格换算：字号半磅 ×2、间距 twips ÷20、行距倍数 line/240、缩进 firstLineChars/100、页面 mm→twips；
- 标题识别优先级：`w:outlineLvl` > 内置样式 ID > 样式名称 > 编号模式 > 字体特征；记录依据 + 置信度（high/medium/low）；标题识别前先判定论文标题；
- 未知值一律为 `null`（前端显示「未知」），不猜测。

**模板反向解析**（`template_parser.py`）

- 从模板段落/样式抽取 RuleSet；
- 输出 confidence_report：每个目标的 explicit / inferred / missing 及来源；
- 缺失属性保持 null，不填充臆测值。

**格式差异**（`diff.py`）

- 按 scope 映射目标类型；逐元素比较字号、中/西文字体、加粗、对齐、行距、缩进、段前段后、页面参数；
- 输出 `{diff_count, high_count, checked_elements, diffs[]}`，每项包含当前值、目标值、建议动作与级别。

**格式应用**（`applier.py`）

- 仅修改被规则命中的 `w:pPr` / `w:rPr` 属性；含公式/域的段落跳过并记录；
- 通过替换 zip 中变更的 XML 部件重建 DOCX，保留其余部件；
- 应用后重新解析验证：ZIP 部件集合一致、文本逐段一致、图片/表格数量不减少、媒体列表一致；
- 重新计算剩余差异，结果随任务返回。

### 2.6 科研绘图引擎（V1.1 科学设计系统）

- 主题库含 8 套完整 Token（配色序列、字体、字号、线宽、刻度、图例、色带），`ChartSpecModel` 覆盖坐标轴/图例/统计/多面板参数；
- 13 种图表通过统一渲染管线分发；ROC/PR/相关性/生存曲线/显著性均由真实数据计算，不依赖 AI；
- 统一导出 SVG / PDF（矢量）与 PNG / TIFF（300/600 DPI）；
- `ChartSpecModel` 使用 Pydantic 校验图表类型与字段约束；
- 主题解析：内置主题 → 自定义主题 → 覆盖项（theme_overrides）；
- Matplotlib Agg 后端，中文字体按「主题字体 → 常见中文字体 → DejaVu Sans」回退并记录警告；
- SVG 使用 `svg.fonttype=none` 保持文字可编辑；PNG 按 DPI 设置输出；
- 缺失值剔除并写入 warnings；生成 SVG / PNG 后注册为文件记录，图表可重复编辑与导出。

### 2.7 质量检查引擎

- 四条独立检查器：标点、标题编号、图表编号与引用、格式一致性；
- 每个问题包含：issue_id、类型、严重度、段落索引、原文、描述、建议、是否可自动修复、修复方案；
- 自动修复仅支持安全的文本级替换（空格压缩、英文标点、连续标点）；其他问题禁用自动修复并提示人工处理；
- 修复基于最新修复文件链，原文件不动；每次修复记录 fixed_file_id。

### 2.8 Agent 子系统

- `planner.build_plan`：确定性意图识别（模板提取 / 格式应用 / 图表 / 三线表 / 数据画像 / 检查 / 显式样式指令），生成步骤与参数；可选 LLM 仅用于补充建议并明确标注「仅供参考」；
- `validate_plan`：只允许已注册工具，禁止任意命令/路径参数；
- `orchestrator`：用户确认才执行；同步工具直接执行，任务型工具创建子任务并等待；步骤间支持引用（模板产物、上一步输出、自动字段选择）；记录事件日志；
- 结果汇总：outputs、report_id、template_id 等，可下载。

### 2.9 流程图引擎（V1.1）

- 11 类自定义节点组件共享 `BaseDiagramNode` 几何渲染，节点类型统一 `dl-` 前缀避免 Vue Flow 内置样式冲突；
- 三套设计 Token（Academic / Engineering / Minimal）通过 provide 注入节点；
- Dagre 自动布局支持 TB/LR/BT/RL，反馈边与跨层边使用侧边走廊；
- 编辑器与 SVG/PNG 导出复用 `diagramRouting.ts` 路由；PDF 由后端 ReportLab 绘制并嵌入 SimHei，保证中文矢量文字；
- 图数据以 JSON 持久化（主题、方向、节点尺寸、边样式），支持继续编辑。

### 2.10 前端架构

- 路由级懒加载；`AppLayout` 统一导航与用户区；
- Axios 拦截器解包信封、401 跳转登录、统一错误提示；
- 任务型操作统一调用 `pollJob` 展示进度；
- 文档工作台三栏布局（文件 / 工作区 / 信息）；图表工作台三栏（数据 / 配置 / 预览与历史）；助手三栏（上下文 / 对话 / 状态与工具）；
- 响应式：≤1280px 三栏收敛为两栏或单栏，保证窄窗口可用。

## 3. 数据模型概览

详见 [DATABASE.md](DATABASE.md)。核心表：users、projects、files、templates、template_versions、document_analyses、document_versions、chart_specs、visual_themes、jobs、agent_runs、audit_reports、diagrams。

## 4. 安全设计

| 风险 | 措施 |
|---|---|
| 越权访问 | 所有查询带 owner 校验；403 明确返回 |
| 任意文件访问 | 系统生成存储键；`resolve_key` 防穿越；下载仅通过文件 ID |
| 上传攻击 | 扩展名白名单；ZIP 结构与解压限制；大小上限 |
| 命令/注入 | 不允许任意 SQL/Shell/路径；Agent 仅能调用注册工具；参数 Pydantic 校验 |
| 密钥泄露 | LLM Key 仅服务端环境变量；前端无任何 Key；文档与仓库不含真实密钥 |
| 覆盖用户数据 | 原文件只读；导出新文件；启动脚本只迁移与种子，不删除数据 |

## 5. 技术取舍

- **SQLite + 单 Worker**：比赛演示与单机部署零外部依赖；PostgreSQL 与独立 Worker 作为配置项保留；
- **结构化预览而非分页渲染**：当前环境无 LibreOffice，拒绝伪造分页效果；
- **OOXML 节点级修改而非整篇重建**：最大限度保留原始结构、媒体与样式；
- **确定性规划器 + 可选 LLM**：无 Key 也能完整演示，避免将外部依赖伪装为已启用。

## 6. 部署视图

见 [DEPLOYMENT.md](DEPLOYMENT.md)。前端 `vite build` 静态产物；后端 Uvicorn 单进程；Nginx 反代示例；健康检查 `/health`。