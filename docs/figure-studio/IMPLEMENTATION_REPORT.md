# DocuLab 论文配图优化与验证

完成日期：2026-11-26（Asia/Shanghai）。本次按用户确认的范围交付**本地矢量生成、配图提示词和图片服务接口预留**。不把未接入的图片模型、图生图或全文语义理解标为已实现。

## 本次结果

新增左侧「论文配图」入口 `/figures`，形成内容输入 → 模块/关系确认 → 构图与功能配色 → 矢量预览 → 保存/导出 → 节点编辑的完整流程。原科研数据图工作台和流程图编辑器继续保留。

启动方式不变：运行项目根目录 `start.bat`。更新后应先关闭旧服务，再启动并刷新浏览器。无需数据库迁移和依赖升级。

### 使用方式

1. 进入「论文配图」，粘贴摘要/方法，或导入 UTF-8 TXT、DOCX。规则模式建议每行填写「模块名：说明」。可点击「载入示例」体验分支、融合及创新强调。
2. 分析生成后，确认模块标签、说明、形态和创新强调；编辑以1开始的有向关系，例如 `1→2, 1→3, 2→4`。空白表示不连线。
3. 选择构图与配色，点击「更新配图」。内容已修改但尚未更新时，会禁用保存和导出，避免导出旧预览。
4. 选择画布比例、毫米宽度和DPI，导出SVG/PNG/PDF。印刷文字小于约7pt时会提示调整尺寸、比例或内容量。
5. 保存方案后可以重开；再次保存更新同一条记录。进入节点编辑器可继续拖动、调整尺寸、修改连线和分组。节点编辑器保存时保留配图方案元数据。
6. 提示词可以修改、复制或下载TXT；当前本地模式不会把它发送给图片服务。

## 参考研究与实际实现

研究了 [CCF-Figure](https://github.com/Deepshare-Official/CCF-Figure) 的研究类型与构图选择方法，以及 [academic-figure-generator](https://github.com/LigphiDonk/academic-figure-generator) 的论文到提示词、配色与编辑流程，并查看了后者的实际架构图和网络图示例。参考来源和MIT许可见 [第三方说明](references/THIRD_PARTY_NOTICES.md)。没有引入两仓库的可执行代码、依赖或运行配置。

| 能力 | 本次实现 | 真实边界 |
|---|---|---|
| 内容输入 | 粘贴、TXT、DOCX，5MB导入限制，24000字文本限制 | 暂不解析PDF或扫描件；截断会提示 |
| 研究类型 | 方法、机制、基准、规律、机器人、交叉应用、综述7类 | 默认是可解释的关键词推荐，不是论文语义理解 |
| 文本模型分析 | 可选调用项目原有服务端LLM适配器，结构化解析与校验 | 未配置返回409，响应无效返回502；本次没有外部模型实调用或质量认证 |
| 构图 | 总览、架构、机制、闭环、多面板、实验框架、评测、对比、数据构建、跨领域、分类树11类 | 架构/评测/应用共享分阶段骨架；规律图使用实验框架，不虚构曲线 |
| 颜色与层次 | 5组功能配色、最多3个语义色族，浅色填充，核心模块加粗描边 | 包含色盲友好蓝橙绿；尚未对任意用户配色做模拟认证 |
| 文字 | 主副标签、短标签、优先整词换行、中英文混排 | 很长标签会缩小；印刷可读性仍需作者确认 |
| 编辑 | 2–12个方案模块、最多40个自定义关系，可进入原节点编辑器 | 自定义关系校验非法编号、自环和重复；原节点编辑器上限仍为200节点/400边 |
| SVG | 真正的图形/路径/文字，物理宽高和固定比例 | 为可编辑文字，依赖目标机器字体，不宣称自带字体 |
| PNG | 按毫米×DPI生成像素，写入pHYs密度，4000万像素预算 | 浏览器栅格化；超预算拒绝 |
| PDF | 固定物理页框、矢量图形、嵌入本机使用的中英文字体 | 与浏览器字体绘制存在细微字重差异，路径和预计算文字行盒共用 |
| 保存恢复 | 原Diagram表的版本化GraphSpec及figure_studio元数据 | 无新增表、无迁移；按账号隔离；保存结构与提示词及输出设置 |
| AI图片生成 | 定义ImageRequest / ImageResult / ImageProvider协议 | 未实现服务商适配器，不显示伪造的生成按钮或进度 |

原文片段提取保留来源摘要和SHA-256。自动连接是构图建议，不代表已验证论文中的因果关系。页面区分自动结构检查与需作者确认的科学内容，不把所有检查自动标绿。

参考项目的密集内部模块、专业符号、模型生成的复杂插图效果，仍需要更丰富的图形组件、真实语义分析及图片模型支持。本次交付可编辑的本地结构图和提示词流程，**不宣称已经复现全部参考效果或达到期刊投稿认证**。

## 验证证据

使用独立验证库和专用测试账号，后端8022 / 前端5189。浏览器为本机Chrome，真实页面视口1440×900。未对业务库运行迁移、重置或测试写入。

| 检查 | 最终结果 | 证据 |
|---|---|---|
| 后端全量回归 | 221 passed，219 warnings，80.98秒 | `pytest-verified.log` |
| 配图专项参数案例 | 包括7类研究类型、11种构图×2/5/12模块、不重叠/组边界、真实导入、权限和保存更新 | `backend/tests/test_figure_studio.py`；已包含在全量结果中 |
| 前端单测 | 14 passed，含整词换行、PNG密度与SVG转义 | `frontend-tests-verified.log` |
| 类型检查 | 通过 | `typecheck-verified.log` |
| 生产构建 | 通过，15.73秒；独立目录 | `build-verified.log` |
| 浏览器交互 | 12/12通过，页面异常0 | `browser-results.json`、`browser-verified.log` |
| 11种构图真实导出 | 每种使用8个作者提供的测试模块生成SVG/PNG；路径未穿过其他节点 | `layout-*.svg/png`、浏览器结果最后一项 |
| SVG结构 | 0个嵌入位图 | `artifact-inspection.json` |
| PNG像素与密度 | 2126×1196，299.9994 DPI（300 DPI的整数ppm近似） | `sample.png`、`artifact-inspection.json` |
| PDF页框 | 510.2362×287.0079 pt，即180×101.25 mm | `sample.pdf`、`artifact-inspection.json` |
| PDF矢量/字体 | 22个矢量绘制、0位图、无越界文字；实际使用Arial Bold和SimHei均嵌入 | `artifact-inspection.json` |
| PDF目视核验 | Poppler、MuPDF两种渲染器检查中文、边界、连线与完整性 | `sample-pdf-poppler.png`、`sample-pdf-mupdf.png` |

PDF资源字典还包含ReportLab默认Helvetica资源，但该字体未用于本样例正文，未把它误报为实际字体缺失。测试warnings主要来自原测试短JWT密钥和现有TestClient弃用提示，未隐藏。

开发期间保留的早期失败记录不作为最终通过证据：沙箱SQLite/网络/realpath限制已通过隔离环境重新验证；方案恢复时的响应式对象复制问题已修复；测试对新增可读性提示的误判也已修正。最终证据以带`verified`的日志与`browser-results.json`为准。

### 页面和输出

![工作台实际页面](studio-1440.png)

![本地矢量配图的PDF渲染](sample-pdf-poppler.png)

![11类构图检查联系表](layouts-contact-sheet.png)

节点编辑器截图：`node-editor-1440.png`。示例同时保留 `sample.svg`、`sample.png`、`sample.pdf` 和 `sample-prompt.txt`，均来自真实页面下载。

## 实现文件

| 文件 | 作用 |
|---|---|
| `backend/app/schemas/figure.py` | 配图Brief、模块、关系和参数限制 |
| `backend/app/engines/visual/figure_studio.py` | 分类、原文提取、布局、结构化方案与提示词 |
| `backend/app/api/v1/figures.py` | 目录、导入、方案生成、保存和权限检查 |
| `backend/app/main.py` | 注册配图路由 |
| `backend/app/infrastructure/llm/image_provider.py` | 图片生成服务协议预留，不含模拟实现 |
| `backend/app/api/v1/diagrams.py` | 可选固定物理尺寸PDF请求参数 |
| `backend/app/engines/visual/diagram_pdf.py` | 出版面板、物理页框、整词换行 |
| `frontend/src/types/figure.ts`、`frontend/src/api/figures.ts` | 前后端契约与API |
| `frontend/src/views/figure/FigureStudioView.vue` | 内容、预览、编辑、提示词、保存和自检页面 |
| `frontend/src/utils/figureExport.ts` | 固定比例SVG、PNG栅格化和DPI元数据 |
| `frontend/src/utils/diagramGeometry.ts` | 面板外观与共享文字换行 |
| `frontend/src/views/diagrams/DiagramsView.vue` | 指定ID打开、保留方案元数据和历史 |
| `frontend/src/router/index.ts`、`frontend/src/layouts/AppLayout.vue` | 入口及导航 |
| `backend/tests/test_figure_studio.py`、`frontend/tests/figureExport.test.mjs` | API/结构/权限/导出/排版回归 |
| `docs/figure-studio/verify_browser.mjs`、`inspect_outputs.py` | 可重跑的真实页面验收与产物检查 |

依赖清单、约束快照、锁文件和启停脚本相对上次清理基线一致，见 `protected-files.json`。业务数据库SHA-256在本次实施前后均为 `442212428AC4A481342016D7CEB0753B0174173C893B1BCCE60BB2B4E894C9FC`。本次未写入`.env`；该文件与11月25日清理基线已有差异，未覆盖或擅自恢复，也不声称它在两阶段之间始终未变。

## 下一阶段边界

后续若接入图片服务，应实现现有ImageProvider协议，使用任务队列与原子产物发布、验证实际返回尺寸/内容，密钥仅保留服务端，并明确图片生成与真实数据绘图的区别。PDF全文解析、图生图编辑、专业内部符号库、自定义多级语义分组及跨平台字体仍需单独实现和验证。
