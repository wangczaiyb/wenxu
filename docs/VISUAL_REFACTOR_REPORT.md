# DocuLab V1.1 视觉引擎专项重构报告

日期：2026-11-21 ｜ 范围：科研绘图引擎、流程图引擎、导出体系、视觉验收

## 1. 重构前后的视觉问题审计

| 模块 | 原有问题 | 根因 |
|---|---|---|
| 科研图表 | Matplotlib 默认风格，字号/边距/刻度不统一；12 类分类刻度全部显示导致重叠；多系列数据标签互相压盖；热力图深色底上使用深色文字；多面板标题与 A/B 字母重复 | 缺少统一设计系统；无刻度稀疏与标签密度策略；文字对比度按阈值猜测；面板标题未与字母标记协同 |
| 图表编辑 | 预览固定缩放、长图被裁切；工作台以表单为主，缺少图层/坐标轴/图例/统计的完整控制 | 预览未做尺寸适配；ChartSpec 能力有限 |
| 流程图 | 所有节点同一种圆角矩形；无自动布局；连线固定曲线，反馈线穿越节点；导出使用 jsPDF 默认字体导致中文丢失；Vue Flow 内置样式与自定义节点类型冲突 | 未建立节点/主题体系；无路由引擎；PDF 字体未嵌入 |
| 导出 | 仅 SVG/PNG；流程图 PDF 文字乱码；导出可能包含空白或裁切 | 缺少 PDF/TIFF 能力与服务端矢量渲染 |

## 2. 科研绘图引擎（V1.1）

### 2.1 科学设计系统

`backend/app/engines/visual/themes.py` 定义共享设计 Token：

- 字体：中文 SimHei，西文 Arial（不可用时回退并记录警告）；
- 字号：标题 10.5 / 轴标签 9 / 刻度 8 / 图例 8 / 标注 7 pt（可按图表覆盖）；
- 线条：数据线 1.3–1.5，网格 0.5，轴线 0.8–1.0，刻度长 3.5–4.0；
- 留白：`constrained_layout` 自动布局 + 导出 `bbox_inches=tight`；
- 导出：SVG/PDF 保留矢量文字（`svg.fonttype=none`、`pdf.fonttype=42`），PNG/TIFF 支持 300/600 DPI。

### 2.2 主题库（8 套）

| ID | 名称 | 色彩特征 |
|---|---|---|
| nature | Nature 低饱和学术 | 蓝灰 / 灰绿 / 暖沙 / 低饱和紫 |
| biomedical | Biomedical 生物医学 | 医学蓝、珊瑚、薄荷、紫 |
| cs | Computer Science 计算机 | 蓝 / 紫 / 青 / 琥珀 |
| engineering | Engineering 工程技术 | 深海军蓝 / 橙 / 青绿，四边轴线 |
| mono | Monochrome 黑白学术 | 8 级灰阶 |
| colorblind | Colorblind-safe 色觉友好 | Okabe–Ito 色板 |
| sci_blue / bio_soft / business | 旧版兼容主题 | 保留用于历史图表 |

每套主题均包含完整 8 色序列、主/辅/强调色、背景、网格、轴线、字体、线宽、标记、热力图色带等完整 Token，而不是单一主色。

### 2.3 图表类型（13 种）

- 基础：柱状（分组/堆叠）、折线、散点（可分组）、箱线、热力图；
- 统计：小提琴、误差线（SD / SEM / 95% CI）、相关性矩阵、ROC（AUC）、PR（AP）、混淆矩阵、Kaplan–Meier 生存曲线；
- 多面板：1×2、1×3、2×2，自动 A/B/C/D 标号、共享坐标轴、统一图例。

所有统计结果由真实数据计算：AUC/AP 由阈值遍历计算，相关性为 Pearson，生存曲线为 Kaplan–Meier，显著性为 Welch t 检验（样本不足时明确告警）。

### 2.4 坐标轴 / 图例 / 统计控制

- 坐标轴：标题、刻度旋转、数值格式（`%.1f` / `{:.2f}`）、范围、轴线宽度、刻度长度/方向、四边轴线开关、网格方向；
- 图例：图内/右上/右下/图外右/下/上、列数、字号、边框、符号缩放、行列间距、标题；
- 统计：误差线类型、样本量 n、数据标签、显著性比较（星号或 p 值）；
- 尺寸：单栏 3.5×2.7 in、双栏 7.2×4.2 in、方形 4.5×4.5 in、自定义；300/600 DPI。

### 2.5 导出

| 格式 | 实现 | 验证 |
|---|---|---|
| SVG | Matplotlib 矢量，文字保留 | 13 套 SVG，`<text>` 元素可检索 |
| PDF | Matplotlib 矢量，TrueType 嵌入 | 13 套 PDF，`%PDF` 校验 |
| PNG | 指定 DPI 位图 | 300 DPI，单栏约 1054 px 宽 |
| TIFF | LZW 压缩，指定 DPI | 13 套 TIFF |

## 3. 流程图引擎（V1.1）

### 3.1 节点体系（11 类）

Start / End（胶囊）、Process（矩形）、Decision（菱形）、Input / Output（平行四边形）、Database（圆柱）、Model（六边形）、Service（带顶部强调条与状态点）、Group（虚线容器）、Note（折角注释）。每类节点具有独立几何形状与主题配色，而非仅改背景色。

### 3.2 三套设计语言

- **Academic**：白底、低饱和、细线条、无阴影，适合论文插图；
- **Engineering**：模块化分层配色、服务卡片强调条、轻阴影、加粗轴线，适合系统架构；
- **Minimal**：纯黑白、零圆角、弱装饰，强调流程关系。

### 3.3 自动布局与连线

- Dagre 自动布局，支持 TB / LR / BT / RL 四个方向；
- 节点间距、层间距按主题配置；自动避免节点重叠；
- 反馈边与跨层边自动切换为侧边走廊路由，避免穿越节点；
- 连线支持直线、正交、折线、曲线；单向/双向/无箭头、虚线、线宽、颜色、标签；
- 编辑器与 SVG/PNG/PDF 导出共用同一套路由引擎（`diagramRouting.ts`），保证预览与导出一致。

### 3.4 编辑器能力

- 11 类节点库点击添加；拖拽、缩放、平移、框选；
- 节点文字/副标题、类型切换、宽高、字号、加粗、填充/边框/文字颜色；
- 连线属性完整编辑；
- 撤销/重做（60 步）、复制/粘贴、删除、六向对齐；
- 专注模式（隐藏侧栏放大画布）、适应画布；
- 保存到云端（graph_data v2，含主题、方向、节点尺寸、边样式），可继续编辑。

### 3.5 模板库（8 个结构化模板）

科研技术路线图、算法执行流程图、AI 系统架构图、软件系统架构图、数据处理流程图、实验设计流程图、模型训练流程图、业务流程图。模板均为真实节点与连线数据结构，应用后自动布局。

### 3.6 导出（SVG / PNG / 矢量 PDF）

- SVG：自绘矢量图形，自动裁切内容边界，包含文字/连线/箭头/颜色，不含编辑器 UI；
- PNG：由同一 SVG 以 2× 分辨率渲染；
- PDF：服务端 ReportLab 重新绘制矢量图形并嵌入 SimHei 字体子集，中文可检索、可复制（`POST /api/v1/diagrams/export`）；
- 导出边界会为侧边走廊与长标签预留空间，避免裁切。

## 4. 视觉验收（真实产物）

运行 `node scripts/visual_acceptance.mjs`（Playwright + Chrome，1440×900）生成：

### 4.1 科研图表

| 验收图表 | 编辑器截图 | SVG | PNG | PDF | TIFF |
|---|---|---|---|---|---|
| 柱状图（Nature，误差线+显著性） | `screenshots/chart-bar-nature.png` | ✔ | ✔ | ✔ | ✔ |
| 折线图（Biomedical，图外图例） | `screenshots/chart-line-biomedical.png` | ✔ | ✔ | ✔ | ✔ |
| 散点图（CS，分组） | `screenshots/chart-scatter-cs.png` | ✔ | ✔ | ✔ | ✔ |
| 箱线图（Engineering） | `screenshots/chart-box-engineering.png` | ✔ | ✔ | ✔ | ✔ |
| 热力图（Nature） | `screenshots/chart-heatmap-nature.png` | ✔ | ✔ | ✔ | ✔ |
| ROC 曲线（Colorblind-safe） | `screenshots/chart-roc-colorblind.png` | ✔ | ✔ | ✔ | ✔ |
| 2×2 多面板组合图 | `screenshots/chart-multi-2x2.png` | ✔ | ✔ | ✔ | ✔ |

另生成小提琴、误差线、相关性、PR、混淆矩阵、生存曲线 6 套扩展图表全套格式（`docs/visual/charts/`）。

### 4.2 流程图

| 验收流程图 | 编辑器截图（专注模式） | SVG | PNG | PDF |
|---|---|---|---|---|
| 科研技术路线图 | `screenshots/flowchart-research-route.png` | ✔ | ✔ | ✔ |
| AI 系统架构图 | `screenshots/flowchart-ai-architecture.png` | ✔ | ✔ | ✔ |
| 算法执行流程图 | `screenshots/flowchart-algorithm-flow.png` | ✔ | ✔ | ✔ |
| 数据处理流程图 | `screenshots/flowchart-data-pipeline.png` | ✔ | ✔ | ✔ |
| 完整编辑器（侧栏可见） | `screenshots/flowchart-editor-full.png` | — | — | — |

PDF 渲染检查图：`docs/visual/flowcharts/_pdf_preview/*.png`（由 PyMuPDF 从真实 PDF 渲染）。

### 4.3 检查项结论

| 检查项 | 结论 |
|---|---|
| 字体清晰 | 通过：截图 1440×900；导出 PDF 中文可提取（如「研究问题」「数据质量合格」） |
| 图形平衡 | 通过：自动布局 + 内容边界裁切；多面板统一留白 |
| 文字重叠 | 通过：分类刻度自动稀疏；柱状标签 >16 柱自动隐藏并告警；垂直连线标签侧移 |
| 颜色协调 | 通过：8 套低饱和/色觉友好主题；热力图按色带亮度选择文字颜色 |
| 图例遮挡数据 | 通过：图外图例位置支持；ROC 图例位于空白区域 |
| 连线穿过节点 | 通过：反馈边/跨层边走侧边走廊，导出与编辑器一致 |
| 导出与预览一致 | 通过：SVG/PNG/PDF 共用节点几何与路由规则 |

## 5. 本次修复的关键缺陷

1. 折线图分类刻度全部显示 → 自动按 ≤12 个刻度稀疏；
2. 多系列柱状数据标签堆叠 → 超过 16 柱自动隐藏并给出告警；
3. 热力图深底深字 → 基于色带真实亮度自动选择黑/白文字；
4. 多面板标题与字母重复 → 自动移除标题中的 `A.` 前缀；
5. Vue Flow 内置 `input/output/group` 样式污染自定义节点 → 节点类型统一加 `dl-` 前缀；
6. 反馈连线穿越节点且标签压住节点 → 侧边走廊路由 + 标签外移 + 导出边界扩展；
7. 流程图 PDF 中文乱码（jsPDF 默认字体）→ 服务端 ReportLab + SimHei 嵌入，中文可检索；
8. 多面板预览在 520px 视口被裁切 → 预览按容器宽高等比适配；
9. 数据文件列表重复 → 按文件名保留最新上传（显示时间区分）。

## 6. 限制与后续

- PDF 流程图由客户端提交图形 JSON 到后端渲染，依赖登录态；离线纯前端部署时需保留后端 PDF 接口；
- 分组节点当前作为可拖拽的虚线容器使用，尚未实现真正的父子节点收纳；
- 自动布局使用 Dagre；超大图（>200 节点）导出有上限保护；
- 视觉验收为 Playwright 真实浏览器 1440×900，未引入视觉回归像素比对。

## 7. 复现命令

```powershell
# 1. 启动
.\scripts\dev.ps1

# 2. 真实生成 13 张图表 + 4 张流程图、截图与导出
node scripts\visual_acceptance.mjs
# 仅重拍截图（复用已有图表）： $env:SKIP_GEN=1; node scripts\visual_acceptance.mjs

# 3. 自动化测试
backend\.venv\Scripts\python.exe -m pytest backend\tests -q
cd frontend; npx vue-tsc --noEmit; npm run build
```