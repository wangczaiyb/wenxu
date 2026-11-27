# 文序 Wenxu

**让文档有序，让研究清晰。**

文序整合论文文档处理、科研数据绘图、技术流程图、论文配图、三线表和数据分析。本仓库提供完整前后端源码，以及无需后端的浏览器本地处理模式。

![文序产品首页](docs/manual/images/01-home.png)

[图文使用手册](docs/USER_MANUAL.md) · [安装与部署](docs/DEPLOYMENT.md) · [Render完整后端方案](docs/RENDER_DEPLOYMENT.md) · [API文档](docs/API.md) · [发布验证](docs/RELEASE_VERIFICATION.md)

## 选择运行模式

| 能力 | 完整服务端模式（默认） | 浏览器本地处理模式 |
|---|---|---|
| 进入工作台 | 邮箱＋密码注册/登录，无验证码 | 首页直接进入，不需要登录 |
| 运行环境 | Vue＋FastAPI＋数据库＋Worker | 浏览器，支持静态托管 |
| 文档 | 结构识别、模板、差异/应用、质量检查和版本导出 | 本地DOCX解析与有限格式处理，复杂对象跳过并报告 |
| 科研绘图 | 13类图表、统计曲线与多面板，Matplotlib渲染 | 柱状、折线、散点、箱线、热力图，ECharts渲染 |
| 流程图 | 编辑、分组、布局、撤销重做、保存恢复 | 本地编辑与工程JSON导入导出 |
| 论文配图 | 规则方案、可选文本模型、方案保存、转入节点编辑器 | 本地规则、模块/关系编辑、图形与提示词导出 |
| 导出 | 科研SVG/PNG/PDF/TIFF；流程图SVG/PNG/PDF | 支持模块的SVG/PNG、DOCX、CSV、工程JSON；无PDF/TIFF |
| 数据 | 数据库与文件存储，可重开 | 仅页面内存，刷新/关闭后清空 |

AI位图生成仅预留服务接口，尚未接入。规则配图不等于大模型生图。示例数据为合成数据，不代表真实实验结论。

## 完整的工作台

![完整模式科研绘图](docs/manual/images/06-chart.png)

| 模块 | 主要流程 |
|---|---|
| 文档工作台 | DOCX → 结构识别 → 模板/规则 → 格式差异 → 应用并下载新文件 |
| 科研绘图 | CSV/XLSX → 字段映射 → 主题/参数 → 生成 → 导出 |
| 论文配图 | 方法内容 → 模块/关系 → 构图/配色 → 矢量图及提示词 |
| 流程图 | 节点/连线 → 布局/分组 → 保存或导出工程与图片 |
| 数据分析 | 字段画像、描述统计、相关性与数据分布 |
| 三线表 | DOCX/XLSX → 选择表格 → 边框/字体 → DOCX |
| AI助手 | 执行计划 → 用户确认 → 真实工具；无模型时使用规则规划 |

## 快速启动：完整服务端模式

本次在 **Windows、Python 3.13、Node.js 24、Chrome** 上验证。其他系统请检查中文字体和依赖兼容性。

首次安装，在PowerShell执行：

```powershell
git clone https://github.com/wangczaiyb/wenxu.git DocuLab
cd DocuLab
py -3.13 -m venv backend/.venv
.\backend\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
cd frontend
npm ci
cd ..
.\start.bat
```

以后双击`start.bat`启动，双击`stop.bat`关闭。启动脚本会在`.env`不存在时创建配置并生成随机`SECRET_KEY`，执行增量迁移及内置模板/主题初始化。仓库不附带开发者数据库、账号和私人文件。

- 首页：<http://localhost:5173/>
- 注册：<http://localhost:5173/register>
- 登录：<http://localhost:5173/login>
- API：<http://127.0.0.1:8000/docs>
- 健康检查：<http://127.0.0.1:8000/health>

注册只需邮箱和密码，成功后自动进入工作台。SMTP仅影响找回密码等邮件流程，不阻止注册登录。

Git Bash / Linux / macOS已有正确虚拟环境后可运行`bash scripts/dev.sh`，关闭使用`bash scripts/stop.sh`。详见[部署说明](docs/DEPLOYMENT.md)。

## 快速启动：浏览器本地处理模式

不需要Python、数据库、SMTP和AI密钥：

```powershell
cd frontend
npm ci
npm run dev -- --mode browser
```

打开终端显示的地址，点击「进入工作台」。文件仅在本地内存处理，请及时下载结果。

构建静态托管版本：

```powershell
npm run build:browser
npm run preview -- --outDir dist-browser
```

发布目录是 **`frontend/dist-browser/`**；托管服务需要SPA路由回退，避免刷新`/dashboard`、`/charts`等路径时404。`build:showcase`是单独的案例展示构建，不能替代可操作工作台。

![浏览器本地处理工作台](docs/manual/images/browser/02-dashboard-1440.png)

## 五分钟上手

1. 完整模式先注册登录；浏览器模式直接进入。
2. 导入[合成实验数据 growth.csv](docs/manual/examples/growth.csv)。
3. 「科研绘图」中选X轴`Time`，Y轴`Control`、`Treatment`。
4. 调整图表类型、标题、图例和配色，生成并导出。
5. 「论文配图」输入按行排列的方法模块，生成后进入节点编辑器继续修改。

示例输出：[柱状图PNG](docs/manual/examples/server-bar.png) · [矢量SVG](docs/manual/examples/server-bar.svg) · [多面板PDF](docs/manual/examples/server-multi.pdf)

![真实生成的2×2多面板图](docs/manual/examples/server-multi.png)

文档练习使用`samples/thesis_messy.docx`，Excel练习使用`samples/experiment_data.xlsx`。详细步骤和按钮位置见[使用手册](docs/USER_MANUAL.md)。

## AI与配置

完整模式下进入「设置」，填写兼容Chat Completions协议的Base URL、Model ID与API Key，先测试再保存。配置立即生效，重启后保留；密钥留空沿用，更换地址需重新填写对应密钥。

网页配置保存在服务端`storage/settings/llm.json`，优先于环境变量；不回显密钥，不写入浏览器持久存储。配置依赖文件权限保护，不是加密密钥库。模型配置接口保留本机限制，不应直接向所有互联网用户开放。

配置项见`.env.example`。真实`.env`、数据库及其备份、运行时存储、依赖目录和构建产物均被Git排除。不要把密钥放进`VITE_*`或提交到仓库。

## 技术栈与目录

- 前端：Vue 3、TypeScript、Vite、Element Plus、Pinia、Vue Router、ECharts、Vue Flow、Dagre、JSZip。
- 后端：FastAPI、Pydantic、SQLAlchemy、Alembic、SQLite。
- 引擎：python-docx、lxml、Pandas、NumPy、SciPy、Matplotlib、OpenPyXL、ReportLab。
- 浏览器Excel解析：随项目分发的SheetJS脚本及其[许可证](frontend/public/vendor/SheetJS-LICENSE.txt)。

```text
backend/app/             API、账号、引擎、存储、模型与Worker
backend/migrations/      增量迁移
backend/tests/           后端回归测试
frontend/src/views/      首页、认证、两种模式的业务页面
frontend/src/runtime/    浏览器本地文件、图表与文档处理
frontend/tests/          前端测试与独立样例输入
frontend/public/         品牌与公开运行资源
samples/                 DOCX、XLSX、CSV合成样例
scripts/                 启停、初始化、浏览器验收
docs/USER_MANUAL.md      图文使用手册
docs/manual/             截图、输入与真实导出结果
```

## 验证与边界

2026-11-27发布前：后端 **253项通过**，前端 **18项通过**，类型检查和两种生产构建通过。浏览器版 **55项验收通过**，无私人后端请求、无Web Storage写入；完整模式另经真实注册、生成与页面操作核验。

```powershell
# 项目根目录，后端测试使用独立临时数据库
.\backend\.venv\Scripts\python.exe -m pytest backend/tests -q

# frontend目录
npm test
npm run typecheck
npm run build
npm run build:browser
```

- 文档是结构化预览，不等同于Word精确分页；复杂公式和域代码按能力跳过并报告，输出需在Word/WPS复核。
- 浏览器版不包含全部服务端统计、PDF/TIFF、AI调用和云端保存。
- 无模型时使用规则能力，没有实时AI位图服务。
- 跨平台字体需额外验证，当前结果不代表期刊投稿认证。
- 发布源码不等于已部署线上服务，部署需匹配后端和持久化能力。

## 文档

- [图文使用手册](docs/USER_MANUAL.md)
- [部署说明](docs/DEPLOYMENT.md)
- [邮箱密码认证](docs/AUTH_IMPLEMENTATION.md)
- [API](docs/API.md) · [架构](docs/SAD.md) · [数据库](docs/DATABASE.md)
- [本次发布验证](docs/RELEASE_VERIFICATION.md)
- [第三方说明](docs/THIRD_PARTY_NOTICES.md)

本项目尚未在根目录指定整体开源许可证；公开仓库不代表自动授予任意用途的许可。第三方依赖和引用素材遵循各自许可证。
