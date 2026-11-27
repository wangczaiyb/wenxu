# 文序 Render 完整后端部署方案

日期：2026-11-27。源码：<https://github.com/wangczaiyb/wenxu>。

本文是可执行部署方案。创建 Blueprint 计划不等于服务已上线；须审核计划并确认付费资源后才应用。本次目标工作区为用户确认的 **My Workspace**。

## 本次执行状态

已创建 [wenxu Blueprint 草稿](https://dashboard.render.com/blueprint/exs-dc4oo9lg1s2s73f8te40)，部署文件已推送 GitHub。Render 平台预检当前返回 **`need_payment_info`**，表示工作区需要先配置支付信息；没有成功生成可应用计划，也未创建 Web 服务或磁盘，尚未上线。

接受下述费用后，请由账号持有人在 [Render Billing](https://dashboard.render.com/billing) 配置支付信息，勿把银行卡资料发到聊天中。完成后重新生成资源计划，核对只有本方案的新服务/磁盘，再明确同意应用。不能审批失败的计划，也不能把绑定支付方式等同于同意应用计划。

## 服务组成

| 项目 | 配置 |
|---|---|
| Web 服务 | `wenxu`，Docker，新加坡区域，单实例 |
| 前端 | Node 24 构建 Vue，Python 同源提供 `frontend/dist` |
| 后端 | Python 3.13 / FastAPI，绑定 `0.0.0.0:$PORT` |
| Worker | API 内启动一个 Worker，图表由隔离子进程渲染 |
| 计算规格 | `0.5c-512mb`，0.5 CPU / 512 MB |
| 持久磁盘 | 1 GB，挂载 `/var/data` |
| 数据库 | SQLite：`/var/data/wenxu.db` |
| 用户文件 | `/var/data/storage`，包含上传、任务结果和应用存储 |
| 就绪检查 | `/ready`；数据库/存储异常时返回 HTTP 503 |
| 退出清理 | 停止领取任务并等待当前 Worker 清理，仍受平台终止时限约束 |
| 安全配置 | `APP_ENV=production`、Secure/HttpOnly Cookie、关闭演示免登录，Render 生成随机 `SECRET_KEY` |

预计基础费用：计算 **US$7/月** + 1 GB SSD **US$0.25/月** = **US$7.25/月**，以 Render 实际账单和计费周期为准。此估算不包含超额流量、构建额度、第三方 AI 或邮件服务费用。无需为本方案升级工作区套餐，也不创建独立 Postgres、Redis 或 Worker 付费实例。

价格核对来源：[Render 定价](https://render.com/pricing)、[计算规格](https://render.com/docs/compute-plans)、[持久磁盘](https://render.com/docs/disks)。512 MB 为最低起步配置；大型数据、高 DPI 多面板和并发任务可能触及内存上限。若发生 OOM，应评估实际日志后调整，**本方案不自动升级付费规格**。下一级 `1c-2g` 计算费用为 US$25/月，加 1 GB 磁盘共 US$25.25/月。

## 新增部署文件

- [`render.yaml`](../render.yaml)：版本管理的 Render Blueprint。
- [`Dockerfile`](../Dockerfile)：前端构建与 Python 运行镜像；安装开源中文/西文字体。
- [`.dockerignore`](../.dockerignore)：排除本机密钥、数据库、用户文件和开发环境。
- [`scripts/start_render.py`](../scripts/start_render.py)：在磁盘挂载后执行迁移、填充模板，再以单 API 进程启动。
- [`backend/app/render_app.py`](../backend/app/render_app.py)：同源 API、就绪检查和前端入口。
- [`backend/app/hosting.py`](../backend/app/hosting.py)：Vue 路由直接打开/刷新；缺失资源和未知 API 保持 404。

构建或 pre-deploy 阶段看不到持久磁盘，因此不能在这两个阶段迁移本方案的 SQLite。迁移位于启动阶段，失败时不启动服务。后续版本只升级结构和幂等填充内置内容，不重建业务数据。

## 上线步骤

1. 确认 `render.yaml` 和 Dockerfile 已推送到 `main`。
2. 在 My Workspace 创建 Blueprint 计划，仅创建新的资源，不接管其他项目。
3. 审核计划：应只有一个 Web 服务和它的 1 GB 磁盘；确认规格、价格与环境变量。
4. 用户明确同意后应用计划。Render 构建镜像、挂载磁盘、迁移并启动服务。
5. 等待具体部署状态为 `live`，再使用平台实际分配的 HTTPS 地址访问。创建服务成功不代表上线成功。
6. 逐项验证下面的业务闭环，再宣布部署完成。

可手动打开：[从仓库创建 Render Blueprint](https://dashboard.render.com/blueprint/new?repo=https%3A%2F%2Fgithub.com%2Fwangczaiyb%2Fwenxu)。最终域名由 Render 分配，本文不预先声明某个域名已上线。

若 Git 提供方尚未连接，先在 Render 完成连接。当前配置请求每次提交自动部署；能否触发取决于 Git 提供方连接，公共仓库 URL 部署可能仍须手动触发。不能只看 YAML 就断言自动部署已生效。

## 验收标准

- 首页 `/`、`/register`、`/login`、`/dashboard` 和已存在的工作台深层链接直接访问、刷新正常。
- `/ready` 返回 200，数据库/存储正常，Worker 状态正常。
- 使用独立测试账号完成真实邮箱密码注册、退出、登录；无需 SMTP。
- 上传手册 `growth.csv`，映射 Control/Treatment，实际通过 Worker 生成并下载 SVG/PNG/PDF/TIFF。
- 流程图编辑、保存、重新打开、中文 PDF 导出均正常。
- DOCX 处理和导出可用；无外部模型时规则能力正常。
- 人工复核测试数据后执行一次受控重启，账号、工程和导出文件仍可恢复。该步骤在真正部署后执行，尚未验证前不得声称已验证持久化。
- 未知 `/api`、不存在的 JS/图片返回 404，不返回首页 HTML。
- 模型设置 API 在生产环境返回 403；服务端模型仅由管理员配置。

## AI、邮件与公网限制

注册/登录不依赖邮件。找回密码需要管理员在 Render Environment 配置 `SMTP_*`。API 密钥和邮箱授权码不上传 GitHub、不写进前端包。

LLM 可通过 Render 环境变量 `LLM_PROVIDER`、`LLM_BASE_URL`、`LLM_MODEL`、`LLM_API_KEY` 配置。原有前端模型设置是**本机实例管理**入口；公网部署不开放给任意注册用户修改全站密钥，生产环境统一返回 403。AI 位图生成仍为预留协议，不把部署当作生图供应商已接入。

单磁盘仅供一个服务实例使用，本方案不横向扩展 API 或外置 Worker。部署与重启可能短暂停服。持久存储不等于已具备数据库一致性备份：上线后应使用 SQLite `backup()` 及对应文件备份，不把磁盘快照当作数据库备份证明。

Render 平台预检明确拒绝磁盘服务的 `maxShutdownDelaySeconds`，即使官方 JSON Schema 接受这一字段；本方案已删除该项，以平台校验为准。发布前应等待长任务完成；服务强制停止可能中断正在运行的任务，不能把已完成文件的恢复测试等同于未完成任务跨容器继续执行。

## 本机复核

准备阶段验证结果：后端全量回归 **273 passed**（含新增20项生产部署检查）；Vue/TypeScript检查及完整前端构建通过。生产入口经独立SQLite、HTTPS ASGI客户端和真实进程内Worker验证，8组检查通过：页面路由、就绪探针、API/资源404、生产Cookie注册、模型设置权限、CSV上传、四种真实图表输出，以及关闭并重新进入应用生命周期后的账号/工程/文件恢复。退出清理适配后已重跑该闭环，未再出现测试进程的句柄退出异常。

这些结果**不是 Linux 容器构建、Render 云端重启或公网浏览器验收结果**。本机没有 Docker 或 Render CLI；已通过官方最新 JSON Schema 结构校验，平台资源校验以 Blueprint 计划结果为准。确认部署后仍需完成容器构建和在线验收。

```powershell
# 项目根目录；测试使用隔离数据库
.\backend\.venv\Scripts\python.exe -m pytest backend/tests -q
cd frontend
npm run typecheck
npm run build
```

安装 Docker 后可执行 `docker build -t wenxu .`，再用 `docker run --env-file <本机私有配置> -p 10000:10000 -v wenxu-data:/var/data wenxu` 验证 Linux 镜像。私有配置至少应提供随机 `SECRET_KEY`；不要在命令参数或聊天中公开密钥。生产 Cookie 要求 HTTPS，本机 HTTP 访问的登录 Cookie 验收应通过 HTTPS 测试代理或受信任的本地测试客户端。

本机没有 Docker/Render CLI 时，不宣称完成容器构建或 CLI 验证；使用官方 JSON Schema 检查结构，并以 Render 的 Blueprint 计划结果为平台校验依据。
