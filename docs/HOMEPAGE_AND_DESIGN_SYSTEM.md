# 文序 Wenxu 首页与设计系统

## 1. 目标与范围

本次改造面向两类界面，品牌为中文“文序”、英文“Wenxu”，标语为“让文档有序，让研究清晰。”：

- **公开产品首页**：以成熟科学软件品牌为参考，强调编辑式布局、产品能力证据和清晰转化路径，不使用 Apple 标识或复制其品牌素材。
- **登录后工作空间**：参考 Apple HIG 的清晰、克制与一致性原则，重用 Element Plus，建立统一的外壳、控件和状态样式。

科学编辑器底层模型不在视觉改造范围内：ChartSpec、图表数据、科学配色、导出字体与物理尺寸、统计结果、流程图节点/边模型以及保存结构均保持不变。

## 2. 公开首页

### 信息架构

首页由以下区块组成：

1. 固定品牌导航与登录/注册入口。
2. 编辑式 Hero：价值主张、支持格式、真实产品界面舞台。
3. 六项核心能力 Bento Grid。
4. 四步工作流。
5. 产品界面预览。
6. 最终转化区与页脚。

主要实现：

- `frontend/src/views/home/HomeView.vue`
- `frontend/src/components/home/HomeHeader.vue`
- `frontend/src/components/home/HeroProductStage.vue`
- `frontend/src/components/home/CapabilityVisual.vue`
- `frontend/src/components/home/WorkflowSteps.vue`
- `frontend/src/components/home/ProductPreview.vue`

### 视觉与动效原则

- 使用有限面积的 Mesh Gradient 与环境光，避免全屏高饱和装饰。
- 玻璃效果仅用于导航和少量浮层，正文与核心内容保持实底、高可读性。
- 产品预览使用真实界面语言，不以装饰性插图冒充功能。
- 滚动揭示通过 `IntersectionObserver` 单次触发；`prefers-reduced-motion: reduce` 时直接显示内容。
- Hero 视差仅在桌面端且用户未要求减少动态效果时启用。
- 所有交互控件具有 hover、focus-visible、active、disabled 状态。

## 3. 设计令牌

令牌集中在 `frontend/src/styles/main.css`，同时映射到 Element Plus CSS 变量。

| 类别 | 示例 |
|---|---|
| 品牌色 | `--dl-primary: #0066cc`、`--dl-dark: #1d1d1f`、`--dl-teal: #0f8a83` |
| 语义色 | `--dl-success`、`--dl-warning`、`--dl-danger` |
| 背景与文本 | `--dl-bg`、`--dl-card`、`--dl-text`、`--dl-text-secondary`、`--dl-text-tertiary` |
| 边框 | `--dl-border`、`--dl-border-subtle` |
| 字体 | `--dl-font-sans`、`--dl-font-mono` |
| 字号 | `--dl-text-xs` 至 `--dl-text-2xl` |
| 间距 | 4 / 8 / 12 / 16 / 20 / 24 / 32 / 40 / 48px |
| 圆角 | 8 / 12 / 16 / 24px |
| 阴影 | `--dl-shadow-sm`、`--dl-shadow-md`、`--dl-shadow-lg` |
| 动效 | 160ms / 220ms / 440ms，统一缓动曲线 |
| 层级 | sticky 20、drawer 40、dialog 50、message 60 |
| 控件状态 | hover、pressed、focus、disabled |

## 4. 工作空间组件规范

- **Sidebar**：文序 Logo、品牌、主导航、研究工具、AI 配置状态；移动端转为抽屉。
- **Top Bar**：当前位置、服务状态、账户菜单。
- **按钮**：主按钮、次按钮、文本按钮、图标按钮；加载态不改变布局尺寸。
- **表单**：统一标签、帮助文本、错误文本、密码可见性与禁用状态。
- **表格与列表**：清晰表头、行 hover、空状态与操作列。
- **反馈**：成功、警告、错误、加载与空状态使用统一语义色和图标。
- **Dialog/Drawer**：复用 Element Plus，保持焦点管理和键盘关闭能力。
- **响应式**：390px 使用抽屉导航和单列布局；768px 保持可读密度；1440px 与 1920px 使用受控最大内容宽度。

## 5. 可访问性

- 页面提供跳转到主内容的链接。
- 导航、按钮、图标按钮和表单控件具有可访问名称。
- 焦点样式使用 `--dl-state-focus`，不以颜色作为唯一状态提示。
- 对话框与抽屉由 Element Plus 管理焦点和 Esc 关闭。
- 正文与背景对比度按 WCAG AA 目标检查；装饰性图形使用 `aria-hidden`。
- 支持键盘操作与减少动态效果偏好。

## 6. 截图

截图位于 `docs/screenshots/redesign/`：

- `01-home-1440.png`
- `02-home-full-1440.png`
- `home-390.png`
- `home-768.png`
- `home-1920.png`
- `06-dashboard-1440.png`
- `07-login-1440.png`
- `08-logout-login-1440.png`
- `09-forgot-password-1440.png`
- `10-reset-password-1440.png`
- `11-dashboard-390.png`
- `12-charts-768.png`
- `13-settings-1440.png`
- `14-diagrams-1920.png`
- `15-login-390.png`
- `16-register-768.png`
- `17-forgot-390.png`
- `18-reset-1440.png`
