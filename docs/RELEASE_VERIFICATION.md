# 文序 GitHub 首次发布验证

日期：2026-11-27。目标仓库：<https://github.com/wangczaiyb/wenxu>。

本次发布完整前后端源码、浏览器本地处理实现、内置模板/样例、启停脚本、迁移、测试及图文手册，不包含开发者本机数据库或私人上传文件。

## 运行验证

| 检查 | 结果 |
|---|---|
| 后端完整回归 | 253 passed，269 warnings，63.64秒 |
| 前端单元测试 | 18 passed |
| TypeScript/Vue类型检查 | 通过 |
| 完整模式生产构建 | 通过，14.90秒 |
| 浏览器模式生产构建 | 通过，10.86秒 |
| 浏览器本地模式真实验收 | 55/55检查通过，页面异常0，无私人后端请求，无Web Storage写入 |
| 手册完整模式操作 | 10组通过，页面异常0 |
| 全新数据库初始化 | 独立空SQLite执行全部Alembic迁移及内置模板/主题填充成功 |

后端测试使用独立临时SQLite；手册使用8025后端及5192前端，另用5193浏览器模式，所有数据均为合成输入及隔离测试账号。注册实际不依赖SMTP。图表由真实Worker生成SVG/PNG/PDF/TIFF，手册示例保留下载文件。

手册覆盖首页、注册、登录、工作台、项目、科研绘图、多面板、导出设置、文档结构与格式规则、分析、三线表、论文配图/提示词、流程图、模型设置和模板中心。共26张页面截图，其中17张服务端页面、9张本地模式页面；图片在`docs/manual/images/`。

警告主要来自测试短JWT密钥和依赖弃用提示，未隐藏，也不据此推断业务实例的实际密钥长度。跨OS字体、真实外部邮件/模型供应商和互联网部署不在本次验证结果中。

## 仓库整理

- 新建本地Git仓库，上传前确认目标远程没有已有分支，不进行强制推送。
- README重写为当前版本说明，明确完整模式与浏览器模式的边界。
- 新增`docs/USER_MANUAL.md`及合成输入和实际输出。
- 浏览器验收输入移到`frontend/tests/fixtures/browser/`，避免新克隆后依赖本地历史产物。
- 补充随项目提供的SheetJS脚本官方许可证与第三方说明。
- Git排除`.env`、密钥文件、数据库及备份、运行时存储、依赖、构建结果、日志及平台部署元数据。
- 提交前核对本机敏感配置值是否出现在待发布文件中，并检查Git暂存区没有SQLite文件、运行时密钥和超过GitHub单文件限制的内容。

本地详细日志和可重跑采集脚本位于`docs/publication/`；运行时数据及原始日志不会上传。业务源代码和测试保留，未升级依赖版本、未重置业务数据库。

## 复核命令

```powershell
# 项目根目录
.\backend\.venv\Scripts\python.exe -m pytest backend/tests -q

# frontend目录
npm ci
npm test
npm run typecheck
npm run build
npm run build:browser
```

使用本机Chrome运行浏览器验收时，在根目录设置指向浏览器版站点的`WEB_URL`后执行`node scripts/browser_acceptance.mjs`。输入样例随源码提供；脚本默认Chrome路径适用于本次Windows环境，其他系统需调整浏览器可执行路径。

公开GitHub源码不是部署成功的证明。服务端运行仍需要实际Python环境、数据库、文件持久化与执行器；静态托管应构建`dist-browser`并正确配置SPA路由回退。

## Render 完整后端适配复核（2026-11-27）

新增Docker/Blueprint、同源Vue托管、运行时迁移、就绪检查、Worker退出等待、Linux PDF中文字体选择及生产模型设置保护；详见[Render方案](RENDER_DEPLOYMENT.md)。后端回归273 passed（271 warnings），类型检查通过，前端构建通过。另用独立数据库及HTTPS ASGI客户端完成8组生产入口闭环，实际Worker生成SVG/PNG/PDF/TIFF，应用生命周期重开后账号、工程和文件可恢复。此为本机隔离验证，不是Render云端持久化验证。

当前仍须审核付费资源计划；只有用户批准后才应用。没有Docker/Render CLI，未声称完成本机镜像构建或CLI校验；Blueprint结构已按官方JSON Schema验证。
