# DocuLab 独立技术审计与视觉质量评估

审计日期：2026-11-21（Asia/Shanghai）。审计对象：当前本地目录中的代码与实际运行结果。审计边界：Scientific Studio、Diagram Studio 及其共用工程基础。本文不是源代码修复记录。

## 1. 执行结论与真实完成度

**结论：具备真实端到端能力的 MVP，尚未达到可以直接交付科研制图工作的专业软件标准。总体评分 59/100。**

这不是纯界面原型：CSV/XLSX 上传、Pandas 数据处理、Matplotlib 四格式输出、异步任务、SQLite 保存、Vue Flow 编辑、Dagre 布局、浏览器下载都真实存在并运行。不能将其归为 MOCK。也不能以 README 宣称、已有截图或测试全部通过，判定专业功能已经完成。

| 评价对象 | 得分 | 当前判断 |
|---|---:|---|
| Scientific Studio | **23/40** | 基础生成与参数界面丰富；数据映射、分类评估、物理尺寸存在实质错误 |
| Diagram Studio | **24/40** | 基础编辑与三套风格真实可用；导出一致性、路由、历史记录未闭环 |
| 工程质量 | **12/20** | 有分层、模型和测试；数值契约、导出契约、事务及回归覆盖不足 |
| 合计 | **59/100** | 可演示、可继续开发，不能按专业科研软件验收通过 |

真实完成度应表述为“已完成可运行 MVP，专业可靠性验收未完成”。本次只深入审计两个工作台，**不把 59 分解释为全项目开发进度 59%**，也不凭代码量估算整个 DocuLab 的完成百分比。功能清单给出本次可核实的完成状态。

最严重的五类问题：

1. 编辑已有科研图时换数据源，界面选中新 CSV，更新仍使用旧 CSV，输出数值错误（S01）。
2. 分类 X 轴遇到某个系列缺失值时，折线点与刻度错位，甚至逆向连线（S02）。
3. 分类评估会将缺失预测分数填 0、把单类别数据画成 AUC=1，并存在 AP 计算反例（S03—S05）。
4. 流程图 SVG/PNG 数据库节点的主体与顶面分离，偏移内容可被裁掉（D01）。
5. PDF 中分组框会遮住其前面绘制的子节点，造成实质信息缺失（D02）。

最应优先重构：①科研数据与统计语义层；②统一图形场景和导出层；③流程图图模型、编辑命令与布局路由层。

## 2. 方法、环境与只读边界

### 2.1 证据分层

- **运行证据**：真实 HTTP 请求、异步 Worker 结果、Playwright 鼠标/键盘/文件上传/下载、Matplotlib artist 数值、PDF 解析与渲染。
- **代码证据**：检查实现和调用链，不以注释、文件名、README 代替运行验证。
- **视觉证据**：本次新生成的截图、下载产物、Poppler 渲染图；既有 `docs/visual/` 仅作为历史材料，不计作本次验收结果。
- 状态 `FULL` 表示该能力在明确的本次样本和操作范围中完整通过，并非对所有输入、系统和字体的无限保证。`PARTIAL` 表示有真实实现但存在已知缺口；`BROKEN` 表示指定验收路径已经复现错误；其他状态使用用户定义。

### 2.2 实际运行环境

| 项目 | 本次记录 |
|---|---|
| 系统/运行时 | Windows；Python 3.13.12；Node 24.14.0 |
| 前端 | `http://127.0.0.1:5179`，读取原前端源码；独立 launcher 复用 Vue 插件和路径别名，将代理指向审计后端 |
| 后端 | `http://127.0.0.1:8011`，原 FastAPI 应用 |
| 数据库/存储 | `docs/audit/runtime/audit.db` 与 `docs/audit/runtime/storage/`，独立审计数据 |
| Worker | 原 `WorkerThread`，进程内启动；真实轮询领取和执行任务 |
| 浏览器 | 本机 Chrome，Playwright Core；**1440×900，deviceScaleFactor=1** |
| 文件检查 | Pillow、pypdf、MuPDF；Poppler 实际渲染 PDF |

没有修改源代码、前后端配置、依赖版本和原业务数据库。启动器、审计脚本、日志、测试产物均位于 `docs/audit/`。pytest 使用其 `conftest.py` 自带的临时独立数据库，禁用缓存及 Python 字节码写入。构建输出重定向到 `docs/audit/runtime/build/`，没有覆盖原 `frontend/dist`。

启动前建立了 428 个非依赖、非缓存原文件的 SHA-256 基线，包括业务数据库、配置、样本与既有图形；最终复核见 `integrity-check.json`。完整文件索引见 `PROJECT_INVENTORY.md`。

**最终完整性披露**：核心前后端源码、迁移、原测试、配置、依赖文件和业务数据库指纹均未变化；但不能声称整个目录所有文件均未变化。基线建立后，`start.bat`、`stop.bat` 和4个原运行日志发生变化，2个原PID文件消失，新增 `startbat.out`、`stopbat.out`。文件时间显示启停脚本约21:02、原服务输出约21:04—21:06发生变化。本审计会话没有执行或改写这些原启停脚本/日志/PID/输出，不能仅凭指纹确定其他操作者；没有覆盖或恢复这些变化。`integrity-check.json.passed=false` 如实保留，同时单列核心审计对象和业务库未变的结果。它是并行变更观察，不是给产品追加一个未经归因的缺陷。

### 2.3 环境障碍及处理

最初沙箱内 Vite `realpath` 报 `EPERM`；本机 socket 访问报 WinError 10013；pytest 临时 SQLite 打开失败；沙箱 Node REPL 的 Chrome 调试管道不可用。经过自动审批，在受控的本机进程中执行相同审计操作，随后成功完成浏览器、API、测试和构建。第一次的 90 个 setup error 是环境限制，**不作为 90 个产品缺陷计分**；成功重跑为 90 passed。

Vite launcher 仅在运行时指定独立缓存、端口和代理，不修改原配置。原默认端口 5173/8000 的一键启动脚本没有执行，因为它可能初始化原配置、数据库和日志。审计库用 SQLAlchemy metadata 建表；没有在业务库执行迁移。已有业务库只读检查 `integrity_check=ok`，Alembic 版本为 `a172065f4008`。没有验证 PostgreSQL、迁移降级、Linux 字体环境或独立多 Worker 部署。

## 3. 项目目录、技术栈与依赖

### 3.1 实际目录与 Git 状态

逻辑完整目录（逐文件列表在 `PROJECT_INVENTORY.md`，依赖目录不展开）：

```text
DocuLab/
  backend/
    app/api/v1/                    认证、项目、文件、图表、流程图、任务等真实路由
    app/core/                      配置、错误、响应、安全
    app/models/__init__.py         SQLAlchemy 模型
    app/engines/visual/            generator.py / themes.py / diagram_pdf.py
    app/engines/data/profile.py    CSV/XLSX 与画像
    app/engines/document/          文档工程（本次非深入审计对象）
    app/engines/table/ audit/      三线表与质量检查
    app/services/                 种子与任务服务
    app/workers/                  领取任务、执行器、进程内/独立入口
    migrations/versions/          初始 schema、PDF/TIFF 字段迁移
    tests/                        13 个 test_*.py，合计 90 个测试
    requirements.txt / alembic.ini / .venv/
  frontend/
    src/views/chart/ChartWorkbenchView.vue
    src/views/diagrams/DiagramsView.vue
    src/components/chart/ChartPreview.vue
    src/components/diagram/DiagramEdge.vue
    src/components/diagram/nodes/  BaseDiagramNode 与 11 种节点包装组件
    src/utils/                    chartTypes / diagramTheme / diagramTemplates /
                                  diagramRouting / diagramExport
    src/api/ stores/ router/ styles/ layouts/ types/ 其他业务 views/
    package.json / package-lock.json / vite.config.ts / tsconfig.json
    node_modules/
  scripts/                        启停、初始化、演示数据、既有视觉验收
  samples/                        CSV/XLSX/DOCX 样本
  storage/                        原稿、处理文件、图表、导出文件（原件未改）
  docs/                           设计文档、历史验收、screenshots、visual、audit
  doculab.db / .env / .env.example / .gitignore / README.md / 启停脚本 / 原日志
```

在工作区和 `DocuLab` 内执行 `git status --short` 均返回 `fatal: not a git repository`；未发现可用 `.git`。因此不能提供当前分支、提交 SHA、未提交 diff 或版本归属。使用文件哈希核对已审计核心文件，并披露上述其他文件变化，不能替代缺失的版本管理。

### 3.2 实际安装版本

| 前端依赖 | 实际版本 | 后端依赖 | 实际版本 |
|---|---:|---|---:|
| Vue | 3.5.46 | FastAPI | 0.165.0 |
| TypeScript | 5.9.3 | Pydantic | 2.14.4 |
| Vite | 5.4.21 | SQLAlchemy | 2.1.9 |
| Element Plus | 2.14.8 | Pandas | 3.1.1 |
| Pinia / Vue Router | 2.3.1 / 4.6.5 | NumPy / SciPy | 2.5.5 / 1.18.1 |
| Axios / ECharts | 1.21.1 / 5.6.0 | Matplotlib | 3.11.2 |
| Vue Flow Core | 1.48.2 | OpenPyXL | 3.1.5 |
| Dagre | 0.8.5 | ReportLab | 5.1.0 |
| Playwright Core | 1.65.1 | pytest / httpx | 9.2.0 / 0.28.1 |

这些是本机安装结果，不是把 `package.json` 的范围当作版本。完整清单见 `frontend-dependencies.json`、`python-dependencies.json`。后端仅有范围型 requirements，没有本次发现的可复现锁定文件；前端有 lock。没有执行联网漏洞扫描，本文不作依赖漏洞或 CVE 结论。

## 4. 前后端架构与真实数据链路

### 4.1 Scientific Studio

```text
FileUploadButton → /files/upload → 本地存储 + File
ChartWorkbenchView → /charts/data/profile → load_dataframe/profile_dataframe
ChartSpecModel → /charts/generate 或 PUT /charts/{id} → Job
Worker → generate_chart_job → render_chart → Matplotlib Figure
四格式字节 → register_file → File + ChartSpec 的各 export_file_id
GET preview / export → 真实下载
```

核心位置：`backend/app/engines/visual/generator.py:35` 的 PanelSpec、`:49` 的 ChartSpecModel；`:1004` 附近四格式渲染；`:1033` 的任务入口。`frontend/src/utils/chartTypes.ts` 定义界面类型与默认参数，后端另行定义类型和验证。结构化模型真实存在，数据与配置确实关联；源数据重新绑定却没有形成一致的更新契约。

### 4.2 Diagram Studio

```text
11 种节点组件 + Vue Flow 状态 → DiagramsView 内编辑/历史/布局
Dagre 节点位置 → diagramRouting.ts 自定义连线路径
保存 → /diagrams → Diagram.graph_data JSON
SVG → diagramExport.ts 手工重绘
PNG → SVG → Image → Canvas ×2 → Blob
PDF → /diagrams/export → diagram_pdf.py / ReportLab 再次重绘
```

节点、边、位置、样式、主题、方向是结构化 JSON；不是把截图保存成图形。布局逻辑仍在 1,187 行的页面里，没有从 UI 分离。编辑器、SVG、PDF 是三套图形实现，仅部分复用路由；PDF 又复制了一份主题、默认尺寸和路由逻辑。**“使用同一个 graph JSON”不等于“使用同一个渲染结果”。**

### 4.3 API 与数据库

| API | 实现与实际验证 |
|---|---|
| `POST /auth/register`、`/auth/login`、`GET /auth/me` | 独立审计账号实际注册、登录、Cookie 会话 |
| `POST /files/upload`、`GET /files`、`GET /files/{id}/download` | CSV/XLSX 上传与四格式下载实际成功 |
| `POST /charts/data/profile` | 正常表成功；常量列和全缺失数值列复现 500 |
| `POST /charts/generate`、`PUT /charts/{id}`、`GET /charts[/{id}]` | 异步生成、重生成、持久化恢复；换源契约缺陷 |
| `GET /charts/themes`、主题创建/删除 | 列表实际返回 9 个主题；自定义创建/删除只读实现审查，未作为运行通过计入 |
| `GET /charts/{id}/preview`、`POST /charts/{id}/export` | 返回真实 PNG 与真实文件元数据 |
| `GET /jobs/{id}` | 实际观察终态与 warnings/result_data |
| `/diagrams` GET/POST、`/{id}` GET/PUT/DELETE | 浏览器保存/重开；原测试 CRUD 与跨账号隔离通过 |
| `POST /diagrams/export` | 服务端生成真实矢量 PDF；实际打开和渲染 |
| `GET /health` | 数据库、存储、进程内 Worker 正常 |

与本次最相关的模型：`ChartSpec`（`models/__init__.py:105`）、`VisualTheme`（`:124`）、`Diagram`（`:177`）、File、Job、User、Project。ChartSpec 保存来源 ID、配置 JSON、主题和四种输出 ID；Diagram 保存 graph_data JSON。不是浏览器 localStorage 假持久化。

数据库 schema 有真实迁移。部分来源/导出 ID 只是字符串，没有外键；`register_file()` 每个文件都独立 commit，业务生成过程不是单一事务。Graph JSON 没有严格的节点/边 schema、版本迁移和几何校验。认证归属检查存在，不据此推断整个系统已完成安全审计。

## 5. Scientific Studio 实际功能清单

| 能力 | 状态 | 代码与运行依据 / 限制 |
|---|---|---|
| CSV / XLSX 导入与工作表选择 | PARTIAL | `data/profile.py:25`；真实导入成功，退化数值数据画像会 500（S06） |
| 字段画像、缺失值数量、预览 | PARTIAL | `profile_dataframe:51`；正常数据通过，NaN 序列化不完整 |
| X/Y/分组映射 | PARTIAL | UI 与 ChartSpec 均真实；换源、错误 X 字段、分类折线存在错误 |
| 柱状图 | PARTIAL | 12 行月度表成功；全缺失类别被补为 0 |
| 折线图 | BROKEN | 普通时序可用；分类 X 与系列缺失时坐标映射已复现错误 |
| 散点图 | FULL | 分组样本真实渲染，X/Y 以同一索引配对剔除缺失 |
| 箱线图 | FULL | 四组样本真实统计与渲染；不表示任意规模均已测试 |
| 热力图 | FULL | 8×6 矩阵、行列标签与数字注释真实；矢量性另列 |
| ROC | PARTIAL | 双模型正常样本成功；单类别和缺失值处理错误 |
| PR / AP | BROKEN | 类型可生成，但构造反例的 AP 不正确（S05） |
| 小提琴 / 独立误差线 / 相关矩阵 / 混淆矩阵 | FULL | 原测试分别真实生成并下载四格式；边界统计语义不因此保证 |
| 生存曲线 | PARTIAL | 可生成；缺失事件当删失、缺少初始 S(0)=1 线段，见 S12 |
| 主题 / 多系列颜色 / 色觉友好方案 | FULL | 实际 9 个主题（6 个新方案 + 3 个 legacy），色板真实进入渲染；未做色觉模拟认证 |
| 中英文字体 | PARTIAL | 两个配置项存在，但字体栈中文字体优先，英文未独立选择 |
| 标题字号与字体层级 | PARTIAL | 单图 title_size 被忽略；其余坐标/图例字号有真实调用 |
| 坐标范围、刻度、边框、网格 | PARTIAL | 柱/箱/误差线等 y_range 被条件跳过；不是所有参数都生效 |
| 图例位置、列数、字号 | PARTIAL | 基础调用存在；柱图自动图例遮数据、多面板颜色契约不一致 |
| SD / SEM / 95% CI 误差线 | PARTIAL | SD/SEM 真实计算；CI 固定 1.96 正态近似，未说明假设；堆叠柱不绘制误差 |
| 显著性标记 | PARTIAL | 真实 Welch t 检验，p=0.00466 与参考一致；仅柱图第一 Y 系列、无多重比较方案 |
| 2×2 多面板编辑 | PARTIAL | 有独立 PanelSpec、类型/字段/标题；不是单图图片拼排；布局容量和系列配色有缺陷 |
| A/B/C/D 编号 | FULL | 真实渲染 text，图像/PDF 已查看 |
| 共享坐标 / 统一图例 | PARTIAL | share_axes 统一控制 X 和 Y；缺少按面板轴/单位兼容性检查；统一图例颜色会误指 |
| 每面板独立来源、单位/轴/样式 | NOT_IMPLEMENTED | PanelSpec 仅 type/x/y/group/title；所有子图共用 DataFrame 和主图大部分参数 |
| 保存与重新打开 | FULL | API/数据库与浏览器恢复真实通过 |
| 修改参数重新生成 | PARTIAL | 更换主题、600 DPI 可重新渲染，来源切换没有正确重绑定 |
| SVG | PARTIAL | 有真实路径/文字；矩阵及色条含 image，字体未嵌入 |
| PNG | PARTIAL | 300/600 DPI 元数据真实；物理尺寸和未提交参数问题 |
| PDF | PARTIAL | 能正常打开，字体嵌入；含矩阵栅格对象，尺寸不严格 |
| TIFF | PARTIAL | 真实 TIFF/LZW 和 DPI；共享尺寸问题 |
| 指定 DPI | FULL | 300 实测 299.9994；600 实测 599.9988，属于格式量化误差 |
| 指定物理宽高 | BROKEN | tight 裁切改变外框；ROC 请求 3.5 in，PDF 实际约 2.580 in 宽 |
| 图表级告警/统计溯源 | PARTIAL | Job 保存结果，ChartSpec 不保存告警；打开图表时清空告警 |

没有发现需要标为 MOCK 的核心科研图；也没有把没有界面的独立数据/面板能力算作已实现。

## 6. 科研绘图专业视觉评估

### 6.1 七种必测图表及真实数据

本次将 `samples/experiment_data.xlsx` 复制上传为审计文件，数据通过真实接口导入；不把样本当成真实科研结论。所有图均由输入数值生成，无手绘替代。

| 类型 | 数据/主题 | 运行结果与检查 |
|---|---|---|
| 柱图 | 月度能耗 12 行，2 系列，Nature | 四格式成功；缺失类别画 0；自动图例覆盖右侧柱子 |
| 折线 | 时序对比，Biomedical | 四格式成功，普通日期序列视觉清楚；分类缺失反例失败 |
| 散点 | 温度散点，建筑类型分组，CS | 四格式成功；图例与左上数据点接近，需人工确认遮挡 |
| 箱线 | 分组实验四组，Engineering | 四格式成功；中位数、须和异常点可辨识 |
| 热力 | 指标矩阵 8×6，Nature | 四格式成功；注释对比度基本合理；SVG/PDF 不是全矢量 |
| ROC | 分类评估 180 行，双模型，Colorblind | 正常样本 AUC 0.965 / 0.857，四格式成功；边界测试失败 |
| 2×2 | 月度柱/分布/趋势/相关矩阵，CS | 真实四个子图、A—D、共享图例；趋势与色彩编码有可见错误 |

额外输入：UI CSV A=`[10,20]`，B=`[100,200]`；分类缺失/单类别数据；PR 重复得分反例；A/B 两组各 4 个值的显著性数据。完整 spec、任务 ID、文件 ID、响应码在 `api-results.json` 等证据中。

### 6.2 字体、颜色、布局

- **优点**：有一致的细轴线、低对比网格、7—11 pt 层级、白底、低饱和 Nature 与 Biomedical、黑白与色觉友好调色板。基本箱线、折线和热力图可以经人工调整成为论文插图。
- **字体问题**：`font.sans-serif=[cn,en,...]` 会优先以 SimHei 绘制英文。实际科研 PDF 的正文资源为嵌入的 SimHei，Arial 没有形成独立英文系统；英文视觉较机械。SVG 使用 live text 且无嵌入字体，换机器可能替换。PDF 本次中文正常，不能声称本机发生了字体缺失。
- **颜色问题**：普通多系列有调色板；多面板每次从 palette[0] 开始，按字段名去重的统一图例不能保持同一系列相同颜色。实测 B 在柱图为 `#7FA8A0`，在折线中为 `#3B6E8F`。这是语义一致性问题，不只是审美。
- **布局问题**：自动 `best` 图例在柱图右下压住柱子；外置图例虽然避免遮挡，但扩大实际输出尺寸。2×2 图标题、字母和间距基本协调；单栏下多分类标签仍较密。缺少标签避让/空间预留的契约。
- **界面问题**：1440 宽度触发 `max-width:1500px`，科研参数面板整块移到下方，本次回顶部测得顶部约 y=1405—1550；首屏不能同时看图与调参数。流程图首屏仍为三栏，中心仅约 550 px，工具条换行、长图需滚动或专注模式。两模块布局策略不统一。

### 6.3 出版输出实测

| 样例 | 请求（in / DPI） | PNG 实测像素 | PDF 外框（pt） | 判断 |
|---|---|---|---|---|
| 柱 | 3.5×2.7 / 300 | 1054×814 | 253.200×195.600 | 可用，尺寸不是严格 252×194.4 pt |
| 折线，图例下置 | 3.5×2.7 / 300 | 1054×952 | 253.200×228.664 | 高度明显超出设定 |
| 散点 / 箱线 | 3.5×2.7 / 300 | 1054×814 | 253.200×195.600 | 字体可读，轻微外框差异 |
| 热力 | 3.5×2.7 / 300 | 1054×814 | 253.115×195.600 | 混合矢量/栅格 |
| ROC | 3.5×2.7 / 300 | 775×814 | 185.765×195.600 | 宽度比请求小约 26.3% |
| 2×2 | 7.2×5.2 / 300 | 2164×1747 | 519.560×419.464 | 下置图例扩大高度 |
| 更新后的柱 | 3.5×2.7 / 600 | 2109×1629 | 本探针主要检查 PNG | 600 DPI 元数据真实 |

SVG 不是包着整张 PNG 的假图：基础几何有路径与 text。热力图和含相关矩阵的多面板 SVG 各含 2 个 `<image>`；对应 PDF 含 2 个图像资源。它们应标为“混合输出”，不能概括成所有内容始终矢量。

PNG 是预览使用的真实文件，生成后与同次导出的 PNG 一致。**修改控件但未更新时**，导出仍是上次生成版本；实测把 DPI 控件改为 150 后下载，仍为 299.9994 DPI。界面虽有重新渲染提示，但导出菜单和元信息显示的是草稿值，需要显式区分版本。

PDF 本次均能正常打开，基本图未观察到中文缺字或文字被页面裁掉。13 个 PDF 的解析、字体、图像资源、页框、Poppler 返回码见 `artifact-inspection.json`。不是“PDF 扩展名正确”就判定输出合格。

## 7. Diagram Studio 实际功能清单

| 能力 | 状态 | 实际依据 / 缺口 |
|---|---|---|
| 开始 / 结束节点 | FULL | 真正胶囊轮廓；Minimal 结束为黑底白字 |
| 过程节点 | FULL | 真实矩形/圆角，文字与尺寸可编辑 |
| 判断节点 | FULL | 真实菱形；不是矩形换色 |
| 输入 / 输出节点 | FULL | 平行四边形，语义色区分 |
| 数据库节点（画布） | FULL | 圆柱轮廓真实；SVG/PNG 导出损坏另列 |
| AI 模型节点 | FULL | 六边形 |
| 服务节点 | FULL | 带分隔线与状态点的服务卡片 |
| 分组可视框 | PARTIAL | 有虚线区域；无父子关系与随组移动 |
| 注释节点 | FULL | 折角形状与注释排版 |
| 添加 / 删除节点 | FULL | 逐一点击 11 种组件；删除与关联边处理实际通过 |
| 编辑文字 / 副标题 | FULL | 实际输入，并在图形状态中验证 |
| 修改填充颜色 | FULL | 原选择器两次失败后重定位成功；实测 `#aa3333`，不是产品颜色功能故障 |
| 修改节点尺寸 | FULL | 宽度 168→240 / 248，画布实际更新 |
| 添加 / 删除连接 | FULL | 实际拖源句柄到目标句柄、点击路径删除 |
| 连线标签 | FULL | 实际输入 CUSTOM EDGE 并保存恢复 |
| 箭头单向 / 双向 / 无 | PARTIAL | 三种实际操作通过；导出箭头颜色与边色不一致，样式编辑还切换 renderer |
| TB / LR / BT / RL 自动布局 | FULL | 小型技术路线图四向操作成功，无节点矩形重叠 |
| 避障 / 交叉管理 / 反馈走廊 | PARTIAL | 仅基于两端盒子计算；软件架构模板和 50 节点图复现穿节点 |
| 多选与对齐 | FULL | Ctrl 多选后点击左对齐，x=80 / 360→80 / 80；Shift 点击不产生此次所需多选，属于测试操作修正 |
| 真正分组容器 | NOT_IMPLEMENTED | 无 parentNode/children、相对坐标、组内布局、联动移动 |
| 缩放 / 平移 | FULL | 控制按钮与鼠标中键实操，transform 变化记录 |
| 大型图全览 | PARTIAL | 50 节点 59 边可布局；最小缩放 0.25，适应画布仍无法看全，字过小 |
| 拖拽节点 | FULL | 实际鼠标拖动，保存结构中的 position 改变 |
| 撤销 / 重做 | PARTIAL | 添加/删除/拖动等有历史；单独尺寸/配色修改没有历史 |
| 8 个模板 | FULL | 全部实际应用；其中软件架构模板路由质量不合格 |
| Academic / Engineering / Minimal | FULL | 三套真实主题、各完成 SVG/PNG/PDF 下载 |
| 保存 / 重开 | FULL | 真实 API 与 SQLite，节点、边、位置、数据恢复 |
| SVG | BROKEN | 数据库主体偏移、副标题丢失、长标签裁切 |
| PNG | BROKEN | 基于同一错误 SVG，问题继承；真实 2×输出，不是投稿 DPI 控制 |
| PDF | PARTIAL | 真矢量和嵌入中文字体；分组遮盖节点、字体/连线字号与画布不同 |
| 未保存修改保护 | NOT_IMPLEMENTED | 路由离开/打开已有图无 dirty guard；新建直接清空 |
| 结构化图模型 | PARTIAL | 有 version:2 JSON，但后端只校验 dict，未建立强 schema 与迁移 |

没有发现核心节点库为 MOCK；其几何区别是实质实现。分组框不能等同于真正分组容器。

## 8. 流程图视觉与导出评审

### 8.1 三套设计语言

| 风格 | 优点 | 目前限制 |
|---|---|---|
| Academic 技术路线 | 白底低饱和，菱形/输入/模型语义清楚，反馈虚线可辨 | 默认三栏中心偏窄，长图文字缩小；自动路径不能保证全局避障 |
| Engineering 架构图 | 服务卡片、数据库、模型区别明显，弱阴影和技术副标题增加层级 | SVG/PNG 丢失 Feature Store/Training Pipeline 等副标题；数据库几何异常；PDF 另行排版 |
| Minimal 算法流程 | 黑白节制、结束节点突出、留白与轴向对齐较好 | 没有真正组/泳道；长文本缺少形状内有效区域约束；反馈路径仅局部计算 |

三套风格具有可用基础，不是全盘否定视觉设计。不能因为示例流程整齐而推断复杂图也符合专业规范。

### 8.2 布局与规模测试

- 7 节点、8 边技术路线图，四向布局都运行成功，本次矩形相交检查为 0。
- 8 个模板节点相交检查均为 0；软件系统架构模板有 1 段边穿过无关服务节点。
- 50 节点、59 边测试：节点相交 0，记录 **12 次线段穿越无关节点的内部**；约 403 ms 的测量包括固定等待 300 ms，不能当作准确算法性能基准。
- 路由检测只对正交线段与矩形内部相交做了检查，不声称覆盖所有曲线、形状轮廓与边—边交叉。未实现全局 crossing-minimization/障碍搜索，代码没有使用 Dagre 产生的边路径。
- 大型图“适应”受 minZoom 限制，截图仍只显示部分节点，不具备全图导航与细节阅读闭环。

### 8.3 导出检查结果

| 检查 | 结果 |
|---|---|
| SVG/PNG/PDF 真实下载 | 通过；三套模板和对抗性场景均下载真实文件 |
| 编辑器工具栏 / 选框 / 光标 | 本次导出未混入；为结构重绘而非画布截图 |
| 数据库几何 | **失败**：SVG path 使用绝对 x 却漏加节点 y；主体在画布上方，顶面仍在原位 |
| 文字完整性 | **失败**：SVG 根本不处理 subtitle；PNG 继承。PDF 有副标题 |
| 边界 | **失败**：仅按节点外框+固定 PAD 估计，长边标签超出 SVG，实测 x=-55.36 px |
| 连线位置 | 基础模板一致性较好；修改线型后画布换内建 renderer，导出仍走自定义路由 |
| 字体 | 本机显示正常；SVG 不嵌字，PDF 使用嵌入 SimHei，与画布优先微软雅黑不同 |
| 背景 / 分组 | **失败**：PDF 组框填充并按节点列表后画，遮挡先画的 child；SVG 透明框仍保留 child |
| 边与箭头颜色 | **失败**：自定义红边，SVG marker 仍固定主题灰色；PDF 为红色 |
| PNG 清晰度 | 为 SVG 尺寸×2，未提供物理尺寸、300/600 DPI 或 TIFF；不将“2×”等同“300 DPI” |

对抗图中 PDF 文字提取仍能提取 Visible child，但 Poppler 渲染看不到它：**文本存在于 PDF 数据流，不等于视觉上可见**。此项同时用渲染图和代码核实。

## 9. 实际测试结果与证据索引

### 9.1 自动检查

| 检查 | 本次结果 | 证据 |
|---|---|---|
| 原后端测试 | **90 passed，135 warnings，53.97s** | `pytest-elevated.log`；警告包括测试短 JWT key，不代表业务配置同样短 |
| 前端类型检查 | 通过，exit 0 | `typecheck.log`，执行 `vue-tsc --noEmit -p frontend/tsconfig.json` |
| 隔离生产构建 | 通过，10.30s | `build.log`；原插件/别名，独立 outDir |
| 必测七种图表 | 7/7 任务 SUCCEEDED，28 个四格式文件成功下载 | `api-results.json`、`charts/` |
| 生成后主题/600 DPI 更新 | SUCCEEDED，保存恢复成功 | `api-results.json.probes.regeneration` |
| 浏览器主测试 | 24 个检查块中23个初次完成，1次颜色选择器错误；最终重试成功 | `browser-results.json`、`ui-final-results.json` |
| 后续浏览器检查 | 颜色/对齐初始选择器或组合键失败；修正后两者通过 | `browser-followup-results.json`、`ui-final-results.json`；不把测试脚本错误当产品缺陷 |
| PDF 打开与渲染 | 13/13，单页，Poppler 返回码均 0 | `artifact-inspection.json`、`rendered/` |
| 常量/全缺失画像 | 均 500 | `extra-results.json`，两个独立 request_id |
| 1×2 配 4 子图 | 请求接受，Worker FAILED / IndexError | `api-results.json.probes.layout_overflow` |
| 原数据库只读检查 | integrity ok，迁移版本匹配 | `database-schema-readonly.json` |

主浏览器正常路径未发现未捕获 pageerror；有 favicon 404。退化数据探针实际触发画像 500；后续页面默认选中这些审计文件时会显示真实错误提示。截图中的这些提示不能隐去，也不能误称为所有页面普遍不能打开。

### 9.2 数值反例

| 探针 | 正确期望 | 实际 |
|---|---|---|
| 换源 A→B | B 数据 `[100,200]`，保存 B 的 file_id | 仍保存 A 的 file_id，柱高 `[10,20]` |
| 分类折线 `x=A,B,C`，y1=`1,NaN,3`，y2=`4,5,6` | y1 在 0、2；y2 在 0、1、2 | y1 在 0、1；y2 在 0、2、1，标签仍 A/B/C |
| ROC 缺失预测 | 成对剔除缺失后 AUC=1.0，或拒绝并说明策略 | 填 0 得 AUC=0.500；告警却说“已剔除” |
| 仅正类 `[1,1]` | 拒绝未定义 ROC | SUCCEEDED，导出 SVG 含 `AUC=1.000` |
| AP 重复 recall 反例 | 按阈值累计 AP=0.3601190476 | 0.3333333333 |
| 全缺失柱类别 | 缺失/不绘制并说明 | 画为 0 高度 |
| title_size=30 | 30 pt | 10.5 pt |
| 柱图 y_range=[0,100] | [0,100] | [0,8.4] |
| 图表错误生成 3 次 | Figure 数恢复到基线 0 | 活跃 Figure 为 3 |
| Welch 检验 A=[1,2,3,4] / B=[5,6,7,8] | p=0.0046592149；均值 2.5 / 6.5 | 标注 p=0.00466，正确 |

AP 反例原始数组与计算保存在 `extra-results.json.pr_counterexample`。参考按每个预测阈值分组：增加的 recall 乘该阈值 precision；不是把测试实现原样复制为“参考”。也包含了一个正确的简单 AP 案例，避免只保留失败案例。

### 9.3 浏览器截图与导出路径

以下路径相对 `docs/audit/`；所有浏览器截图均为 1440×900。完整清单在 `SCREENSHOT_INDEX.md`。

| 内容 | 路径 |
|---|---|
| 首页 | `screenshots/homepage.png` |
| 七种图表顶部视图 | `screenshots/chart-bar-top.png`、`chart-line-top.png`、`chart-scatter-top.png`、`chart-box-top.png`、`chart-heatmap-top.png`、`chart-roc-top.png`、`chart-multi-top.png` |
| 换源输出错误 | `screenshots/chart-source-mismatch.png` |
| 科研参数面板 | `screenshots/chart-property-panel-below-fold.png` |
| 流程图完整编辑器 | `screenshots/diagram-initial.png`、`diagram-editor.png` |
| 三风格 | `screenshots/diagram-academic.png`、`diagram-engineering.png`、`diagram-minimal.png` |
| 四向布局 | `screenshots/layout-TB.png`、`layout-LR.png`、`layout-BT.png`、`layout-RL.png` |
| 颜色与多选对齐 | `screenshots/final-color-alignment.png` |
| 保存恢复 | `screenshots/diagram-restored.png` |
| 穿节点 | `screenshots/software-route-piercing.png` |
| 50 节点 | `screenshots/large-50-layout.png` |
| 分组/副标题/边界预览 | `screenshots/adversarial-preview.png` |
| 数据库损坏 PNG | `diagrams/database-subtitle.png` |
| PDF 分组遮挡渲染 | `rendered/diagrams-adversarial.png` |
| 全部导出图/渲染对照 | `rendered/contact-charts.png`、`contact-diagrams.png`、`contact-pdf.png` |

![换源后界面选中 B，图中仍为 A 的 10/20](screenshots/chart-source-mismatch.png)

![SVG/PNG 数据库节点主体与顶面分离](diagrams/database-subtitle.png)

![PDF 分组框遮住 Visible child](rendered/diagrams-adversarial.png)

## 10. 分级问题清单

优先级采用用户定义。P0 为已复现的数值错误或严重输出信息缺失；P1 为主要能力不完整/明显故障；P2 为专业完整性和扩展性不足；P3 为非关键细节。以下行号均针对本地本次检查的源文件。建议均未实施。

### S01 — P0 — Scientific：更换数据源后仍更新旧数据

- **描述/复现**：UI 先用 `ui-source-a.csv` 生成，再上传 B，点“更新图表”；所选 B ID 与保存 source ID 不同，柱高仍 10/20。
- **原因**：selectDataFile 不结束旧 editingId；更新请求仅传 spec；后端 PUT 继续用 c.source_file_id。任务复用已有 ChartSpec 时也未同步来源。
- **影响**：界面与研究数据出处不一致，用户可能提交错误结果。
- **文件/位置**：`frontend/src/views/chart/ChartWorkbenchView.vue:654,714`；`backend/app/api/v1/charts.py:164`；`backend/app/engines/visual/generator.py:1062` 起的旧图复用。
- **建议**：制定显式换源契约，来源与 spec 一次更新并校验归属；或换源时明确新建图。保存来源指纹与渲染版本，禁止新元数据搭配旧输出。
- **证据**：browser-results 的 chart-change-source-while-editing；source-mismatch 截图。**优先级 P0**。

### S02 — P0 — Scientific：分类折线横轴映射错误

- **描述**：缺失值造成每条线独立注册类别，随后用原始 xs 强制重写 tick 标签；A/C 被画到 A/B，第二条线倒序。
- **原因**：先 mask 再把字符串 X 传给 Matplotlib，类别映射在系列之间不一致。错误 x_field 还会静默退化成行号。
- **影响**：趋势、时间顺序、点与标签对应失真；正常样本多面板 C 已可见异常折返。
- **文件/位置**：`backend/app/engines/visual/generator.py:479-519`。
- **建议**：先建立全局有序类别→数值位置映射，所有系列共享；缺失 Y 留断点或显式剔除；显式 X 不存在应拒绝。
- **证据**：`line-mapping-probe.json`、`charts/line-missing-mapping.png`。**优先级 P0**。

### S03 — P0 — Scientific：缺失值策略改变数据且告警失实

- **描述**：全缺失柱均值填 0；ROC/PR 缺失分数填 0；缺失二分类标签映射成 0。ROC 例中 AUC 从成对剔除应得 1.0 变为 0.5。
- **原因**：数值工具提示“已剔除”，下游又填 0；各图型处理不一致。
- **影响**：把未知当实测零值/阴性，统计指标和视觉结论改变。
- **文件/位置**：`generator.py:217-227,405,415,720-727,770,791`。
- **建议**：建立可追溯 missing policy，所有真值/预测/组别成对处理；无有效数据类别用空缺表达；记录剔除行与样本数。
- **证据**：api-results 的 missing_bar_is_zero、extra-results 的 roc_missing_artist/binary_missing。**优先级 P0**。

### S04 — P0 — Scientific：单类别 ROC 被认作完美分类

- **描述**：全正类输入真实 API 生成成功，SVG 写 AUC=1.000。
- **原因**：`positives`、`negatives` 用 max(...,1) 掩盖空类，强制追加 (1,1)；numeric 0/1 标签通道未要求两类齐全。
- **影响**：生成不成立的分类性能结论。
- **文件/位置**：`generator.py:720-747`。
- **建议**：每个分组都验证两类齐全、有限分数及显式 positive_label，未定义时拒绝并指出组名。
- **证据**：`charts/roc-single-class.svg`、extra-results 的 roc_one_class_job。**优先级 P0**。

### S05 — P0 — Scientific：重复 recall 时 AP 计算错误

- **描述**：反例实际 AP=0.3333333333，阈值分组参考=0.3601190476。
- **原因**：把非单调方向构建的 PR 点按 recall 重新 argsort，在重复 recall 时破坏阈值关联，再积分。
- **影响**：模型评估数字错误；不是线条外观误差。
- **文件/位置**：`generator.py:750-765`。
- **建议**：使用经验证的阈值累积算法，明确 AP 定义，保留 ties；覆盖并列分数、重复 recall、全负/全正和缺失。
- **证据**：`extra-results.json.pr_counterexample`。**优先级 P0**。

### S06 — P1 — Scientific：全缺失/常量数值列画像返回 500

- **描述**：`x,y,z\nA,,1\nB,,2` 与常量 y 表均复现服务器内部错误。
- **原因**：describe 全缺失统计和 corr NaN 未递归转为 JSON null；浮点 dtype 上 where(None) 不足以清除 NaN。
- **影响**：合法上传文件进入工作台后无法分析，默认选中它还影响后续页面加载。
- **文件/位置**：`backend/app/engines/data/profile.py:51-91`；`backend/app/api/v1/charts.py:64-77`。
- **建议**：响应 DTO 将所有非有限值转 null，区分“不可计算”和 0；前端按文件处理错误，不让 mounted 流程整体失败。
- **证据**：extra-results 两条 HTTP 500 和 request_id。**优先级 P1**。

### S07 — P1 — Scientific：部分参数控件无实际效果

- **描述**：title_size=30 得 10.5 pt；柱图 y_range=[0,100] 得 [0,8.4]。
- **原因**：单图标题仅读 theme；y_range 被 `not categorical_x` 条件跳过，而分类 X 不应禁止数值 Y 范围。
- **影响**：无法按期刊要求控制版式；UI 承诺与输出不符。
- **文件/位置**：`generator.py:190,319,894-896,998`；`ChartWorkbenchView.vue:254`。
- **建议**：统一解析 effective spec，在正确轴维度应用范围；为每个公开控件建立输出行为验收。
- **证据**：api-results 的 title_size_30/bar_y_range。**优先级 P1**。

### S08 — P1 — Scientific：指定物理尺寸不成立

- **描述**：ROC 宽少约 26.3%；图例下置折线高度变为约 3.176 in，而请求 2.7 in。
- **原因**：figsize 后对四格式一律 `bbox_inches='tight'`，图例在 figure 外；外框随内容改变。
- **影响**：投稿单/双栏尺寸不准确，后续缩放还改变字号。
- **文件/位置**：`generator.py:346-378,950,1011-1020`。
- **建议**：固定最终页框/像素框，在框内预留图例与注释空间；“裁切模式”另设可选项，不能覆盖物理尺寸模式。
- **证据**：artifact-inspection、本文尺寸表。**优先级 P1**。

### S09 — P1 — Scientific：多面板布局容量未校验

- **描述**：4 个子图配 1×2，API 接受后 Worker IndexError。
- **原因**：panel 数仅检查 ≤4，未与 layout 容量关联；直接访问 flat[idx]。
- **影响**：界面允许创建必失败任务，用户只能得到技术异常。
- **文件/位置**：`generator.py:120-128,930-945,954-959`；`ChartWorkbenchView.vue:686-691`。
- **建议**：请求层拒绝不兼容布局，或有明确规则自动扩展；每个 panel 复用单图字段验证。
- **证据**：api-results.layout_overflow。**优先级 P1**。

### S10 — P1 — Scientific：多面板统一图例与子图配色相矛盾

- **描述**：同一字段 B 在柱图绿色、折线蓝色，而共享图例只保留第一次颜色。
- **原因**：各 panel 按局部系列索引分配颜色，图例按文字全局去重。
- **影响**：读者可能误认系列；跨图主题统一不等于语义编码统一。
- **文件/位置**：`generator.py:346-358,899-927` 及各 draw 函数。
- **建议**：在图级生成 series identity→color/marker/label 表，所有子图复用；显式区分局部与共享图例。
- **证据**：`stat-and-theme-probes.json`、`charts/multi-color-encoding.png`。**优先级 P1**。

### S11 — P2 — Scientific/共享：字体配置和可移植性未闭环

- **描述**：中文字体优先覆盖英文；SVG 无字体嵌入；流程图 PDF 用 SimHei，画布优先微软雅黑。
- **原因**：字体栈回退当作中英分别配置；没有共享字体资产/测量层。
- **影响**：专业字体层级不统一；别的机器可能替换字体、改变文字尺寸。
- **文件/位置**：`generator.py:163-210`；`themes.py:8-18`；`frontend/src/utils/diagramTheme.ts:26`；`diagram_pdf.py:19,104-121`。
- **建议**：明确中英 glyph/font policy，统一许可可用字体与测量；SVG 提供转路径或可嵌字方案；跨环境对照验收。
- **证据**：PDF 字体资源与 SVG 字体检查。本机中文并未普遍缺字。**优先级 P2**。

### S12 — P2 — Scientific：统计方法与生存曲线契约不足

- **描述**：95% CI 固定 1.96；n=2 半宽1.96，而正态总体未知方差的 t 区间半宽约12.706。生存曲线从第一次事件后概率开始，没有 (0,1) 线段；缺失事件填0、小数事件截断。
- **原因**：简化方法未暴露假设和数据验证；检验仅第一 Y，未提供校正/配对方案。
- **影响**：无法判断区间和检验是否适用，生存图的起点与删失解释不完整。
- **文件/位置**：`generator.py:244-253,442-477,840-889`。
- **建议**：把 SD/SEM/normal CI/t CI 分开，显示样本量/方法；严格事件0/1、时间非负和 missing policy，补初始点；统计结果结构化存储。
- **证据**：extra-results 的 ci95_n2/survival_initial、有效 Welch 验证。**优先级 P2**。

### S13 — P2 — Scientific：矢量输出描述不精确

- **描述**：热力与相关矩阵使用 imshow；SVG/PDF 嵌 image，界面却称“始终矢量”。
- **原因**：格式名被当作所有内容的渲染方式。
- **影响**：放大矩阵/色条时与用户预期不同，投稿检查可能不符合指定要求。
- **文件/位置**：`generator.py:662,700`；`ChartWorkbenchView.vue:439` 附近尺寸导出提示。
- **建议**：需要全矢量时用网格 patch/pcolormesh 等，或明确混合输出、嵌图有效分辨率；不得只检查文件头。
- **证据**：heatmap.svg/multi.svg 各2 image；PDF 图像资源检查。**优先级 P2**。

### S14 — P2 — Scientific：草稿参数、告警与生成版本混杂

- **描述**：DPI 控件150而下载300；打开旧图清空lastWarnings；默认图例可覆盖柱子。
- **原因**：草稿 spec、已生成 spec、预览状态无明确版本边界；告警只在Job；图例缺少空间预算。
- **影响**：难确认当前输出对应何种配置/缺失策略；用户误以为警告已经消失。
- **文件/位置**：`ChartWorkbenchView.vue:17-18,735-740,777-781`；`generator.py:346-378`；`models/__init__.py:105-121`。
- **建议**：持久化 render snapshot/warnings，显示待更新状态，导出显示生成版本参数；为图例预留区域。
- **证据**：unsaved-dpi.png 的300DPI、打开函数、柱图渲染。**优先级 P2**。

### D01 — P0 — Diagram：数据库节点 SVG/PNG 导出严重错位

- **描述**：节点 y=260，顶面在原位，主体却出现在页面顶端并被裁切。
- **原因**：path 的 Y 用12、h−12等局部值，漏加 b.y；ellipse 却加了 b.y。
- **影响**：常见数据库组件无法可靠导出，图形语义破损。
- **文件/位置**：`frontend/src/utils/diagramExport.ts:116-117`。
- **建议**：节点统一局部坐标+transform；形状定义只保留一份；在非零/负坐标和多尺寸下验证。
- **证据**：`diagrams/database-subtitle.svg/png` 与其 PDF/画布对比。**优先级 P0**。

### D02 — P0 — Diagram：PDF 分组框遮盖节点

- **描述**：先 child 后 group 的图在画布/SVG 可见 child，PDF 的不透明组框把 child 完全盖住。
- **原因**：PDF 组框 fill=1，所有节点按原列表顺序绘制，没有分层。
- **影响**：导出的架构图丢失组成模块；文字提取仍存在，普通文件头/文本检查无法发现。
- **文件/位置**：`backend/app/engines/visual/diagram_pdf.py:382-385,427-430`。
- **建议**：场景明确 group/background/edges/nodes/text 分层；透明组框或先绘背景；使用同一场景图导出。
- **证据**：adversarial.svg/png 与 `rendered/diagrams-adversarial.png`。**优先级 P0**。

### D03 — P1 — Diagram：SVG/PNG 丢失副标题，服务节点文字位置偏移

- **描述**：画布显示 SUBTITLE MUST EXPORT、Feature Store，SVG 没有对应 text；服务主标题额外下移24px。
- **原因**：export builder 只读取label，未处理subtitle；service基线直接加24，与画布flex布局不同。
- **影响**：架构组件技术说明丢失，导出与预览不能互相验收。
- **文件/位置**：`diagramExport.ts:192-212`；对照 `BaseDiagramNode.vue:8-10,43-60`；`diagram_pdf.py:411-425`。
- **建议**：共享文本布局结果，主副标题在形状有效区域内测量与换行，所有输出消费同一行盒。
- **证据**：engineering、database-subtitle、adversarial 三组输出。**优先级 P1**。

### D04 — P1 — Diagram：导出边界不含路径/标签真实外框

- **描述**：长反馈标签左侧超出 SVG −55.36px；现有 PAD 和固定extraX不能覆盖任意内容。
- **原因**：bounds 只统计节点、粗略判断左右走廊；没有统计边、文字、箭头、阴影。
- **影响**：输出标签被裁切，向用户宣称自动完整裁切不成立。
- **文件/位置**：`diagramExport.ts:145-162`；`diagram_pdf.py:215-229`。
- **建议**：对完整场景几何、文字测量与 marker 取并集后计算 viewBox/页框，四个方向都验证。
- **证据**：ui-final-results.svgBounds、adversarial.svg/png。**优先级 P1**。

### D05 — P1 — Diagram：自动路由不能避开其他节点

- **描述**：软件架构模板有1次穿节点；50节点图记录12次线段穿入无关节点。
- **原因**：computeRoute只接收source/target；Dagre仅用于节点位置，丢弃它的边路由信息；固定28px走廊不检查障碍。
- **影响**：复杂技术路线难以读懂，连接关系被节点遮盖。
- **文件/位置**：`frontend/src/utils/diagramRouting.ts:38-108`；`DiagramsView.vue:712-768`；PDF 的复制路由 `diagram_pdf.py:146-183`。
- **建议**：分离 layout 与 obstacle-aware route 服务，使用完整图边界、端口、障碍和边通道，反馈边分配不同通道。
- **证据**：browser-followup-results 的路由metrics、software-route-piercing截图。**优先级 P1**。

### D06 — P1 — Diagram：尺寸、颜色等修改无法独立撤销

- **描述**：刚打开的图 past=0，宽168→248或填充改#aa3333后past仍0，撤销按钮禁用。
- **原因**：applyNodeSize/Style/EdgeStyle等直接变状态，未建立统一编辑命令。文字聚焦偶尔生成的快照会掩盖问题。
- **影响**：用户不能可靠回退样式调整；重做语义也不一致。
- **文件/位置**：`DiagramsView.vue:516-535,549-562,589-641`。
- **建议**：统一命令/事务历史，所有图与主题更改入栈，连续输入合并为一次操作；snapshot应包含影响外观的主题/方向。
- **证据**：browser-followup node-size-clean-history、ui-final-results.color。**优先级 P1**。

### D07 — P1 — Diagram：改连线样式后退出自定义 renderer

- **描述**：初始edge.type='dl'，改直线后type='straight'，`.dl-edge`路径数量从1变0；保存重开又变回dl。
- **原因**：把“视觉线型”写入Vue Flow renderer类型，而导出仍读取data.edgeStyle并使用自定义route。
- **影响**：预览、当前导出、重开后画布可能采用不同连线与标签规则。
- **文件/位置**：`DiagramsView.vue:549-562,845-859`；`DiagramEdge.vue:51-71`；`diagramExport.ts:54-66`。
- **建议**：renderer恒定dl，仅改变结构化edgeStyle；用同一可序列化路径/文本布局供画布和导出使用。
- **证据**：browser-followup 的 edit-edge-style-renderer。**优先级 P1**。

### D08 — P1 — Diagram：分组框没有分组语义

- **描述**：创建/拖动 group 后 child 坐标不跟随，结构中没有parent/children。
- **原因**：group作为普通矩形节点处理，自动布局还按普通节点布局。
- **影响**：不能完成用户预期的模块分组、嵌套和整组移动；不能当专业容器组件验收。
- **文件/位置**：`DiagramsView.vue:361-382,712-735,873-894`；`BaseDiagramNode.vue:92-94`。
- **建议**：建立容器父子模型、相对坐标、拖动传播、层级和布局策略；或明确命名为“区域注释框”。
- **证据**：browser-followup 的 group-move-does-not-move-child。**优先级 P1**。

### D09 — P1 — Diagram：未保存编辑可被无提示清空

- **描述**：新建、打开已存图及路由离开没有统一dirty保护；newDiagram先清空nodes/edges。
- **原因**：没有dirty/version状态和导航守卫；模板替换的确认不能覆盖其他入口。
- **影响**：编辑操作丢失；撤销栈在load/new时也会重置。
- **文件/位置**：`DiagramsView.vue:811-818,825-871,976-986`；`frontend/src/router/index.ts:42` 附近全局守卫仅认证。
- **建议**：保存版本+dirty tracking，统一新建/打开/离开保护；审计草稿可本地恢复。
- **证据**：真实切换图时状态替换；代码缺少相关guard。**优先级 P1**。

### D10 — P2 — Diagram：导出标记、字体和风格细节不一致

- **描述**：自定义红色边的SVG箭头为主题灰色；PDF边标签8px而画布/SVG11px；Minimal的0圆角被`||4`覆盖。
- **原因**：marker按全局theme生成，PDF另有常量，0与未设置混用。
- **影响**：同一图三种输出风格不同，弱化专业一致性。
- **文件/位置**：`diagramExport.ts:102,133,166,180`；`diagram_pdf.py:291-299,331`。
- **建议**：有效风格解析一次，0用空值判断保留；按颜色生成marker并复用字体与字号token。
- **证据**：adversarial红边/灰箭头；PDF/PNG对照。**优先级 P2**。

### D11 — P2 — Diagram：大型图缺少可用全览

- **描述**：50节点图适应画布后仍上下裁切、文字极小。
- **原因**：minZoom=0.25限制和窄画布；没有mini-map/局部聚焦/布局压缩能力。
- **影响**：大型工程图导航和整体平衡评估困难。
- **文件/位置**：`DiagramsView.vue:113-114,771-779,1112-1118`。
- **建议**：按内容提供全览缩放与小地图，编辑缩放和全览缩放分开；控制长链层级与布局宽高。
- **证据**：large-50-layout截图。**优先级 P2**。

### E01 — P2 — 工程：渲染逻辑重复，页面承担过多职责

- **描述**：科研页面1104行、流程页面1187行；节点形状3份、路由2份、主题和默认尺寸前后端重复，any广泛使用。
- **原因**：以页面为中心扩展功能，缺少图形场景契约和核心编辑服务。
- **影响**：新增形状/主题/参数需要多处同步；本次多项导出缺陷就是实际后果。
- **文件/位置**：`ChartWorkbenchView.vue:555`；`DiagramsView.vue:318,712`；`BaseDiagramNode.vue:63`；`diagramExport.ts:98`；`diagram_pdf.py:24,125,146,306`；`generator.py:899,950`。
- **建议**：先抽出数据/图形契约和纯函数，再迁移画布/导出；避免直接重写两个页面而丢失已有功能。
- **证据**：实现比对与D01—D10/S01—S10。**优先级 P2**。

### E02 — P1 — 工程：失败渲染泄漏 Figure，资源预算不充分

- **描述**：连续3次缺字段失败后plt活跃Figure从0变3。最大30×30in、1200DPI意味着可请求约12.96亿像素，未执行该高内存请求。
- **原因**：plt.close只在成功尾部；只分别限制宽高/DPI，没有像素和字节预算，四格式总是同步生成。
- **影响**：重复失败可累积内存；大图阻塞单Worker是代码支持的风险，不把未测试OOM写成已发生。
- **文件/位置**：`generator.py:58-60,950,1004-1023`；`workers/runner.py:26-45`。
- **建议**：try/finally关闭Figure，异常清理部分文件；总像素/行数/任务时间预算；重渲染隔离进程、按需导出。
- **证据**：extra-results.failed_figure_leak；尺寸上限静态计算。**优先级 P1**。

### E03 — P2 — 工程：持久化不是产物级原子操作

- **描述**：一次图表任务的四个文件分别commit；旧文件在最终状态提交前删除；没有生成版本、乐观锁和中断恢复。
- **原因**：register_file同时负责存储和事务；ChartSpec引用原地替换。
- **影响**：中途存储/数据库失败可能留下孤儿文件或不一致引用。此项是代码可达风险，本次没有注入磁盘故障验证。
- **文件/位置**：`api/v1/files.py:18-34`；`generator.py:1080-1095`；`models/__init__.py:105-121`。
- **建议**：临时产物生成、校验、单事务绑定render版本，再异步回收旧版本；加入失败补偿和幂等key。
- **证据**：事务调用链审查，未声称业务数据已损坏。**优先级 P2**。

### E04 — P1 — 工程：现有测试不足以证明科研/视觉正确性

- **描述**：90项通过仍漏掉全部核心反例。图表多以magic bytes/长度/成功状态断言，PDF无视觉断言；无前端编辑历史回归测试。
- **原因**：以“能生成”代替数值oracle、几何/文本完整性和UI状态验证；visual_acceptance偏产物生成与截图。
- **影响**：错误图与损坏导出可被发布为验收通过。
- **文件/位置**：`backend/tests/test_charts.py:27-40,63-80,94-100,136-166`；`test_diagrams.py:39-46`；`scripts/visual_acceptance.mjs:262` 起浏览器流程；`frontend/package.json:7`。
- **建议**：优先为本文反例建立回归，增加数值基准、场景几何与跨格式视觉检查；截图必须明确期望而非仅保存。
- **证据**：pytest结果与本文独立探针对照。**优先级 P1**。

### E05 — P2 — 工程：图形与主题配置缺少强校验和迁移

- **描述**：DiagramSave仅graph_data:dict；导出nodes:list[dict]；自定义theme_config为自由JSON。
- **原因**：数据库JSON结构未经版本化类型校验；缺少跨字段几何约束和迁移服务。
- **影响**：无效/旧结构不能在入口清楚报错；扩展节点后画布与导出易失配。
- **文件/位置**：`api/v1/diagrams.py:38-41,79-83`；`api/v1/charts.py:118-130`；`models/__init__.py:124-132,177-186`。
- **建议**：GraphSpec/NodeSpec/EdgeSpec/VisualTheme schema，验证唯一ID、悬空边、有限坐标、尺寸/颜色、版本；加载前迁移。
- **证据**：接口和模型代码；本次未广泛模糊测试所有畸形JSON。**优先级 P2**。

### E06 — P2 — UI：1440×900 工作区布局不适合参数迭代

- **描述**：科研参数栏下移到首屏外；流程画布窄、工具栏多行；两个模块首屏策略不同。
- **原因**：固定三栏宽度与不同断点，未按工作任务分配空间。
- **影响**：反复上下滚动，无法同时观察图与调参，降低专业工作台效率。
- **文件/位置**：`ChartWorkbenchView.vue:817-844`；`DiagramsView.vue:989-1022,1112-1125`。
- **建议**：统一可折叠/可调整宽度的工具面板，参数抽屉固定在可见区，核心画布保留合理最小宽度。
- **证据**：final-screenshots.json面板坐标、diagram-initial.png。**优先级 P2**。

### E07 — P3 — 共用：favicon 404 和文档能力数字不一致

- **描述**：首页console出现favicon404；README称8套主题，实际9项包含legacy；测试文件数量描述落后。
- **原因**：静态资源与能力文档缺少随构建核对。
- **影响**：不阻断核心能力，但干扰错误监控并降低说明可信度。
- **文件/位置**：`frontend/index.html:1`；`README.md:1` 起相关能力表；`backend/app/engines/visual/themes.py:30`。
- **建议**：补资源或移除无效引用；由实际能力manifest维护文档，区分当前主题与legacy兼容项。
- **证据**：final-screenshots.json.favicon=404、依赖/主题列表。**优先级 P3**。

## 11. 评分细则与依据

### Scientific Studio：23/40

| 项目 | 得分/满分 | 依据 |
|---|---:|---|
| 图表类型和数据处理 | 4/8 | 13类有真实实现、七类本次端到端；S01—S06数据错误扣分 |
| 专业视觉设计 | 8/12 | 主题、基本字级、轴线、四面板真实；字体、图例、系列颜色与界面布局不足 |
| 参数编辑能力 | 4/7 | 多数参数进入spec；标题字号、部分Y范围无效，来源和生成版本混淆 |
| 多面板与统计功能 | 2/5 | 真PanelSpec、字母、Welch检验；AP/ROC边界、CI说明、布局容量和共享编码缺陷 |
| 导出质量 | 5/8 | 四格式真实、300/600DPI、PDF嵌字；物理尺寸不准、混合矢量与SVG字体依赖 |

### Diagram Studio：24/40

| 项目 | 得分/满分 | 依据 |
|---|---:|---|
| 节点组件体系 | 5/7 | 11类实际几何；真分组与形状内文字约束不足 |
| 自动布局 | 6/10 | 四向真实、小模板无节点重叠；复杂边穿节点，50节点无法全览 |
| 连线与结构设计 | 4/7 | 真结构、句柄、标签、箭头；局部路由、renderer切换、无语义容器 |
| 编辑交互 | 5/7 | 请求的主要操作逐项实际完成；样式撤销与未保存保护缺失 |
| 专业视觉质量 | 3/5 | 三套设计有区分，基本层级良好；工作区、文字与跨输出一致性不足 |
| 导出质量 | 1/4 | 三格式真实且无编辑器杂项；数据库损坏、PDF遮挡、副标题丢失、裁切为重大扣分 |

### 工程质量：12/20

| 项目 | 得分/满分 | 依据 |
|---|---:|---|
| 前后端架构 | 3/5 | API/engine/storage/worker分层真实；页面、渲染、主题重复 |
| 数据持久化 | 3/4 | SQLAlchemy/Alembic、重开和归属隔离通过；产物级原子性、版本化不足 |
| 稳定性与异常处理 | 2/4 | 统一响应、Job失败处理存在；退化表500、Figure泄漏、资源预算不足 |
| 测试覆盖 | 2/4 | 90测试与类型/构建通过；缺数值和视觉完整性oracle，不提供虚构的覆盖率百分比 |
| 可扩展性 | 2/3 | ChartSpec、PanelSpec、节点/主题有扩展入口；尚缺强GraphSpec与共享场景 |

这些分数评的是现有能力的可靠性和专业程度，不是页面美观度单项评分。核心数值/输出错误不因类型数量或页面完整而被抵消。

## 12. 技术债务与最优重构方案

### 12.1 优先建立三项稳定契约

1. **数据与统计契约**：DataSourceRef（文件ID、指纹、sheet、字段类型）、清洗策略、有效样本集合、ChartSpec版本、统计结果。数据映射应在渲染前确定，禁止绘图函数自行隐式填充。
2. **场景与导出契约**：节点几何、文字行盒、路径、marker、bounds、字体和绘制层级，产生独立于Vue/ReportLab的场景。SVG先成为权威输出，PNG消费同一SVG；PDF应消费等价场景，而不是再次猜测几何。
3. **编辑与持久化契约**：GraphSpec/NodeSpec/EdgeSpec + parent关系 + 命令事务历史 + dirty/render version。保存、预览、导出明确指向同一版本。

### 12.2 保留现有能力的渐进方案

不建议一次性推翻Vue Flow或Matplotlib。两者已经支撑真实功能，问题集中在语义、状态和跨渲染器边界。先修数据与输出错误并冻结回归样本，再逐步抽取核心纯函数和服务。场景层稳定后迁移画布/导出，不在修界面时同时改统计算法。

建议未来涉及文件：

- 科研：`backend/app/engines/visual/generator.py`、`engines/data/profile.py`、`api/v1/charts.py`、`models/__init__.py`、`frontend/src/views/chart/ChartWorkbenchView.vue`、`utils/chartTypes.ts`、`types/index.ts`、图表测试与新增统计/导出测试。
- 流程图：`frontend/src/views/diagrams/DiagramsView.vue`、`components/diagram/DiagramEdge.vue`、`nodes/BaseDiagramNode.vue`、`utils/diagramTheme.ts`、`diagramRouting.ts`、`diagramExport.ts`、`diagramTemplates.ts`；`backend/app/engines/visual/diagram_pdf.py`、`api/v1/diagrams.py`、流程图测试。
- 共用工程：`api/v1/files.py`、`services/jobs.py`、`workers/runner.py`、数据库模型/迁移、测试基础设施、依赖锁定和构建检查。

### 12.3 推荐开发顺序

**P0数据正确性 → P0导出内容完整性 → P1画像/参数/历史/路由 → 固定出版尺寸与版本管理 → 强模型与统一场景 → 多面板统计专业化 → UI效率与视觉细节。**

可执行任务、文件清单、输入反例、验收阈值和依赖顺序见同目录 `REFACTOR_ROADMAP.md`。本次没有实施任何修复或重构。

## 13. 评估限制与验收判断

- 没有修改/迁移业务数据，没有用真实用户账号操作；所有新业务记录仅存在隔离审计数据库。
- 没有检查全部非核心文档/助手模块，不对全平台的安全、性能或科学正确性作全面认证。
- 仅验证本机Chrome/Windows字体；未完成跨浏览器/跨OS、色觉模拟、真实印刷和投稿系统检查。
- 原测试的通过证明既有断言成立，不能证明统计数字和视觉内容正确；本文给出的失败均区分实际复现与代码风险。
- PDF由pypdf/MuPDF打开并由Poppler渲染检查；没有假称在Acrobat等外部阅读器人工验收。
- 科研出版规范随期刊与学科而异，本报告按字体可读性、数据与标注准确性、语义编码一致性、物理尺寸、完整矢量/混合输出说明和导出一致性评审，不声称存在一个通用“SCI认证”。

**最终判断：当前不达到专业科研软件的整体视觉与可靠性标准。** 基础主题、节点几何和普通图的视觉基础值得保留，但必须先消除数据错误和输出信息缺失，随后才适合做投稿级视觉打磨。
