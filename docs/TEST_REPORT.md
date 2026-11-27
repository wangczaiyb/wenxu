# 文序 Wenxu 测试报告

版本：1.2 ｜ 测试日期：2026-11-27 ｜ 环境：Windows 10.0.26200 / Python 3.13.12 / Node.js 24.14.0

## 1. 结论摘要

| 项目 | 结果 |
|---|---|
| 后端自动化测试 | **253 passed / 0 failed**（最新完整回归，2026-11-27） |
| 前端 TypeScript 类型检查 | 通过（`vue-tsc --noEmit` 无错误） |
| 前端生产构建 | 通过（`vite build`） |
| 真实浏览器端到端验证 | 三个演示场景与全部 10 个页面人工 E2E 通过 |
| 启动脚本验证 | `scripts/dev.sh`、`scripts/dev.ps1`、`start.bat`、`stop.bat` 均实测成功 |
| LLM 在线调用 | **未测试**（未配置 API Key，属环境限制；界面如实显示未配置） |
| PostgreSQL 实库运行 | **未测试**（仅通过 SQLAlchemy 配置支持，未在本环境联调） |
| LibreOffice 分页预览 | **未实现**（环境无 LibreOffice，产品采用结构化预览，不伪造分页） |
| 公网部署 | **未执行**（仓库提供部署说明；未宣称已部署） |

## 2. 后端自动化测试

命令：

```powershell
backend\.venv\Scripts\python.exe -m pytest backend\tests -q
```

结果：`253 passed, 269 warnings in 55.20s`（警告为 JWT 测试密钥长度提示与第三方弃用提示，不影响功能）。

| 测试文件 | 数量 | 覆盖内容 |
|---|---|---|
| test_auth.py | 22 | SMTP 未配置注册登录、真实会话、Cookie、旧账号、禁用账号、并发唯一性、找回密码安全、限流、不明文存储 |
| test_projects.py | 3 | 创建/列表/详情、更新、删除与权限 |
| test_files.py | 8 | 上传白名单、非法扩展名、伪造 DOCX、ZIP 炸弹、下载响应头、越权下载、删除引用保护 |
| test_jobs.py | 6 | 列表/详情、取消、重试、非法状态、越权 |
| test_docx_parser.py | 9 | 标题识别与置信度、标题先于标题页判定、混合字号、页面参数、图片/表格/题注、页眉页脚、人工修正 |
| test_template_parser.py | 7 | 三个示例模板解析、行距与边距、置信度状态、保存模板、规则编辑版本、内置只读 |
| test_format_rules.py | 8 | 单位冲突校验、未知目标拒绝、范围过滤、合并规则 |
| test_format_apply.py | 6 | 修改节点、复杂对象跳过、文本/媒体保持、剩余差异、版本记录、下载 |
| test_charts.py | 9 | 数据画像、五种基础图表、七种统计图表、多面板与控件、非法 spec 422、缺失值、四种格式导出、主题列表 |
| test_tables.py | 7 | 三线边框 XML 断言、内容一致、Excel 转 DOCX、精度、DOCX/XLSX API 转换、**含 NaN 的 XLSX 解析回归**、非法表格索引 |
| test_audit.py | 6 | 标点/编号/引用检查、问题筛选、修复链、忽略、导出、不可修复拒绝 |
| test_agents.py | 11 | 六类意图规划、显式样式指令、确认执行、取消、LLM 未配置状态、未注册工具拒绝、历史与隔离 |
| test_diagrams.py | 3 | 流程图 CRUD 与越权隔离、服务端矢量 PDF 导出、空图/超大图校验 |
| test_diagram_rendering_regressions.py | 9 | 几何/可见性回归（导出缺陷审计） |
| test_scientific_regressions.py | 29 | 独立数据/几何基准（技术审计反例） |
| test_statistical_policies.py | 9 | 统计校正策略 |
| test_studio_contracts.py | 29 | 编辑工作台契约与退化数据 JSON 严格性 |
| test_worker_recovery.py | 8 | Worker 恢复、临时文件批次清理 |

### 测试真实性说明

- 使用真实生成并保存的 DOCX / XLSX / CSV 样例（`samples/`），不是纯内存 mock；
- 格式应用测试解析输出 ZIP 并断言 OOXML 边框 / 样式节点；
- 图表测试由 Matplotlib 真实渲染并校验输出字节；
- 任务测试通过真实 Worker 执行器同步驱动至终态。

## 2.1 V1.1 视觉引擎专项验证

| 项目 | 结果 |
|---|---|
| 图表类型 | 13 种全部由真实数据渲染成功（基础 5 + 统计 7 + 多面板） |
| 图表导出 | 13 套 × SVG/PDF/PNG/TIFF，共 52 个真实文件；SVG 含可检索文本，PDF 为矢量，PNG 300 DPI（单栏约 1054px 宽） |
| 流程图类型 | 11 类节点、3 套主题、8 个结构化模板 |
| 流程图导出 | 4 套验收图 × SVG/PNG/矢量 PDF；PDF 中文可提取（如「研究问题」「数据质量合格」） |
| 自动布局 | Dagre TB/LR/BT/RL；反馈边与跨层边侧边走廊，避免穿越节点 |
| 视觉截图 | Playwright + Chrome，1440×900，共 12 张（7 图表工作台 + 4 流程图 + 1 完整编辑器） |
| 一致性 | SVG/PNG 与编辑器共用路由；PDF 由服务端同构几何重绘 |
| 复现 | `node scripts/visual_acceptance.mjs`（`SKIP_GEN=1` 仅重拍截图） |

测试中发现并修复的视觉缺陷：分类刻度重叠、柱状标签过密、热力图文字对比度、多面板字母重复、Vue Flow 内置节点样式污染、反馈连线穿越节点、jsPDF 中文乱码、多面板预览裁切、重复数据文件列表。

## 3. 前端验证

```powershell
cd frontend
npx vue-tsc --noEmit   # 通过
npm run build          # 通过，产物输出至 frontend/dist
```

构建产物主要体积：`index`（Element Plus + Vue 核心）约 1.29 MB（gzip 418 KB），`DataAnalysisView`（ECharts）约 1.04 MB（gzip 347 KB），其余页面按路由懒加载。生产服务已启用按路由分包。

## 4. 浏览器端到端验证

在 5173 端口真实运行前后端，使用内置浏览器逐页操作验证。

### 4.1 场景一：文档格式规范化

| 步骤 | 实测结果 |
|---|---|
| 上传 thesis_messy.docx | 成功，文件 52.9 KB |
| 自动解析 | 段落 27、标题 9、图片 2、表格 1；识别标题/一二级标题/三级标题/正文/图注/表注/表格/参考文献；页面 Letter 25.4mm 边距 |
| 选择模板并载入规则 | 9 个样式目标全部显示（黑体标题、宋体正文、行距等） |
| 计算差异 | 112 处（高 56 处），明细含当前值 → 目标值 |
| 一键执行 | 任务成功；修改段落 41、跳过 0、剩余差异 0；文本完全一致、图片 2→2、表格 1→1、媒体保持 |
| 版本与下载 | 生成 v1，点击下载触发真实 `GET /files/{id}/download` 200 |

### 4.2 场景二：科研图表

| 步骤 | 实测结果 |
|---|---|
| 上传 experiment_data.xlsx | 成功；12 行 × 4 列；宿舍区 1 个缺失值被识别 |
| 柱状图 | 生成成功，预览来自后端真实渲染，提示「字段 宿舍区 存在 1 个缺失值，绘图时已剔除」 |
| 切换主题并更新 | 主题由 SCI 蓝灰切换为工程科技，重新渲染成功，已保存图表主题记录更新 |
| 热力图 | 切换类型并更新成功，提示「热力图数据含 1 个缺失值，显示为空白」 |
| 导出 | SVG / PNG 导出接口与下载均返回 200 |

### 4.3 场景三：质量检查

| 步骤 | 实测结果 |
|---|---|
| 执行检查 | 12 个问题：高 2 / 中 3 / 低 7；包含多余空格、中英标点混用、连续标点、标题编号跳号、图编号缺失、图未被引用、正文字号不一致 |
| 定位问题 | 可跳转到结构识别对应段落 |
| 确认修复（多余空格） | 成功，已修复计数 1，生成修复稿并可下载；原文件不变 |
| 导出报告 | `GET /audits/{id}/export` → 文件下载 200 |

### 4.4 其他页面

| 页面 | 实测结果 |
|---|---|
| 项目管理 | 创建项目成功；项目详情上传 energy_bar.csv，file_count=1；文件下载可用 |
| 三线表 | 识别 4 行 × 4 列表格；转换为三线表成功，生成 thesis_messy_三线表.docx；报告 `{table_index:0, rows:4, cells:16}` |
| 模板中心 | 查看内置规则（9 目标 + 页面 + 置信度 + JSON）；上传 template_sci.docx 解析并保存为我的模板；复制内置模板成功；编辑规则保存为 v2 |
| 数据分析 | 直方图与相关性矩阵两个 ECharts 画布渲染真实数据；字段概览与统计表正确显示缺失 1 |
| 流程图 | 载入默认 3 节点 2 连线；添加节点后保存，服务端记录 4 节点；SVG / PNG 导出按钮无控制台错误 |
| AI 助手 | 选择 Excel 文件 → 生成计划（data.profile → chart.generate）→ 确认执行 → 两步均成功并产出文件；步骤编号与执行状态显示正确 |
| 设置 | 健康检查显示数据库/存储 ok；AI 未配置提示与配置说明；账号信息正确 |

### 4.5 启动脚本

| 脚本 | 实测结果 |
|---|---|
| `bash scripts/dev.sh` | 环境检测 → `.env` 存在 → 端口空闲 → 数据库迁移与种子 → 后端 `/health` ok → 前端 200；`bash scripts/stop.sh` 关闭后端口释放 |
| `powershell scripts/dev.ps1` | 同上，输出前后端 PID 并写入 `logs/*.pid`；`scripts/stop.ps1` 关闭后端口释放 |
| `start.bat` / `stop.bat` | Windows 双击入口，分别调用 dev.ps1 / stop.ps1 |

## 5. 集成阶段发现并修复的缺陷

| 缺陷 | 原因 | 修复 |
|---|---|---|
| 表格解析接口 500（XLSX 含空值） | pandas StringDtype 的 NaN 直接进入 JSON，FastAPI 禁止 NaN | 单元格统一清洗为空字符串；新增回归测试 |
| 启动脚本后数据库表缺失 | `.env` 中 SQLite 相对路径随工作目录漂移，初始化与运行端使用了不同文件 | 新增 `database_url_effective`，相对路径统一解析到项目根目录 |
| 模板规则编辑器渲染报错 | 页面参数项仍访问 `styles['full_page']` | 改为独立页面参数分支渲染 |
| 助手计划步骤缺少编号/标题 | 规划器步骤仅有 description | `_finish` 补充 step/title 字段 |
| 流程图初始视口过小 | `fit-view-on-init` 早于容器尺寸稳定 | 载入后延迟 `fitView`，并限制最大缩放 |
| 数据分析/流程图窄窗口挤压 | 固定左右栏未做断点 | 增加 ≤1280/1100px 响应式单列规则 |
| 质量检查历史修复计数滞后 | 修复后仅刷新报告未刷新列表 | 增加报告列表同步刷新 |

## 6. 缺陷与限制（如实声明）

1. **AI 模型在线调用未验证**：未提供 API Key。助手在无模型时使用确定性规划器，所有工具真实执行；界面明确显示「AI 模型未配置」。不将 LLM 能力宣传为已验证。
2. **PostgreSQL 未实库联调**：代码与迁移兼容 SQLAlchemy 2，但本环境仅验证 SQLite。
3. **LibreOffice 分页渲染未实现**：采用结构化预览，界面明确说明不模拟精确分页。
4. **未部署到公网**：未提供线上地址；提供生产构建与部署说明。若比赛平台仅支持静态托管，后端必须部署到可运行 Python 服务的环境，静态前端单独部署不等于完整平台部署。
5. **自动化浏览器测试**：本次为真实浏览器人工 E2E（含截图），未引入 Playwright/Cypress 测试套件；因此不宣称「E2E 自动化覆盖率」。
6. 前端对超长文档（>200 段）的结构列表未做虚拟滚动，属性能优化项。

## 7. 复现方式

```powershell
cd DocuLab
backend\.venv\Scripts\python.exe -m pytest backend\tests -q
cd frontend
npx vue-tsc --noEmit
npm run build
node ..\scriptsisual_acceptance.mjs   # 真实生成图表/流程图、导出与 1440×900 截图
```

演示数据生成（可重复执行，会覆盖同名样例文件，不触碰上传数据与数据库）：

```powershell
backend\.venv\Scripts\python.exe scripts\generate_demo_data.py
```

截图：V1.0 见 `docs/screenshots/`；V1.1 视觉验收见 `docs/visual/`（含 `VISUAL_REFACTOR_REPORT.md`）。