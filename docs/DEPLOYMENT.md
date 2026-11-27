# 文序 Wenxu 部署说明

版本：1.0 ｜ 更新：2026-11-27

> Render 完整后端部署请参阅 [可执行方案与费用](RENDER_DEPLOYMENT.md)。该方案包含 Docker、单实例 Worker 和持久磁盘；只有平台部署为 live 且通过在线验收后才认定已上线。以下是通用自托管方式。

## 1. 环境要求

- Python 3.11+（本机验证 3.13.12），Node.js 18+（本机验证 24.14.0）
- 可写文件目录（默认 `storage/`）与数据库文件所在目录
- 生产环境建议 Linux + Nginx；SQLite 适合单机演示，生产多用户建议 PostgreSQL

## 2. 后端

### 2.1 安装

```bash
cd DocuLab/backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

### 2.2 配置

复制 `.env.example` 为项目根目录 `.env`（`DocuLab/.env`），并设置：

| 变量 | 生产建议 |
|---|---|
| `APP_NAME` | 产品显示名称，默认 `文序` |
| `APP_ENV` | `production`（生产环境下 Cookie 设置 Secure，必须 HTTPS） |
| `SECRET_KEY` | 随机 64 位十六进制，例如 `python -c "import secrets;print(secrets.token_hex(32))"` |
| `DATABASE_URL` | SQLite：`sqlite:///./doculab.db`（相对项目根解析）；PostgreSQL：`postgresql+psycopg://user:pass@host:5432/doculab` |
| `STORAGE_ROOT` | 如 `/var/lib/doculab/storage`，需可写 |
| `CORS_ORIGINS` | 实际前端域名，如 `https://doculab.example.com` |
| `WORKER_IN_PROCESS` | `true`：随 API 进程启动单 Worker（简单）；`false`：独立 Worker |
| `MAX_UPLOAD_SIZE_MB` | 按需，默认 20 |
| `LLM_*` | 可选；不配置则确定性功能全部可用 |
| `SMTP_HOST` | 真实 SMTP 服务器，仅找回密码需要；不影响注册登录 |
| `SMTP_PORT` | `587`（STARTTLS）或 `465`（SMTP_SSL） |
| `SMTP_USERNAME` | SMTP 用户名，按服务商要求配置 |
| `SMTP_PASSWORD` | SMTP 密码或授权码，仅保存在服务端 |
| `SMTP_FROM_EMAIL` | 发件人地址，仅找回密码需要 |
| `SMTP_USE_TLS` | `true`；465 端口自动使用 SMTP_SSL |
| `DEMO_MODE` | 默认且生产必须为 `false`；仅 `APP_ENV=development` 时允许开启 |
| `DEMO_USERNAME` | 演示账号用户名（仅开发演示模式生效） |

> **邮件与演示模式**：注册和登录不依赖 SMTP。未配置 `SMTP_HOST` 或 `SMTP_FROM_EMAIL` 时，找回密码入口不可用，发码和重置接口返回 503，不会假称发送成功。免登录演示模式只用于本地开发，生产配置会拒绝 `DEMO_MODE=true`。
>
> **AI 出站连接**：模型接口使用直连，不继承进程环境中的 `HTTP_PROXY`、`HTTPS_PROXY` 或 `NO_PROXY`，避免异常代理配置导致连接测试失败。如果网络必须经过出站代理，应在网关或容器网络层统一配置。

### 2.3 数据库初始化

```bash
cd DocuLab
backend/.venv/bin/python scripts/init_db.py
```

执行 `alembic upgrade head` 并幂等写入内置模板与主题；**不会删除现有数据**。

### 2.4 启动

```bash
cd DocuLab/backend
.venv/bin/python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 1
```

单 Worker 说明：

- SQLite + 进程内 Worker 模式下必须保持 `--workers 1`；
- 如需多进程 API：使用 PostgreSQL，设置 `WORKER_IN_PROCESS=false`，单独启动
  `cd backend && python -m app.workers.runner`（可多实例，任务领取为原子操作）。

### 2.5 健康检查

`GET /health` 返回 `status/database/storage/llm_configured/worker`，可用于负载均衡探针与监控。

## 3. 前端

### 3.1 构建

```bash
cd DocuLab/frontend
npm ci        # 或 npm install
npm run build
```

产物：`frontend/dist/`。

### 3.2 API 地址

开发环境通过 Vite 代理 `/api` 与 `/health` 到 `127.0.0.1:8000`（见 `vite.config.ts`）。
生产环境建议同源部署：Nginx 同时托管静态文件并反代 `/api/` 与 `/health`，前端无需修改代码。

## 4. Nginx 示例（同源部署）

```nginx
server {
    listen 80;
    server_name doculab.example.com;
    return 301 https://$host$request_uri;
}

server {
    listen 443 ssl;
    server_name doculab.example.com;

    ssl_certificate     /etc/ssl/doculab/fullchain.pem;
    ssl_certificate_key /etc/ssl/doculab/privkey.pem;

    client_max_body_size 25m;

    root /opt/doculab/frontend/dist;
    index index.html;

    location / {
        try_files $uri $uri/ /index.html;
    }

    location /api/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    location = /health {
        proxy_pass http://127.0.0.1:8000/health;
    }
}
```

注意：

- `APP_ENV=production` 时登录 Cookie 为 Secure，页面必须通过 HTTPS 访问；
- `CORS_ORIGINS` 与最终域名保持一致（同源部署时跨域不生效，但建议配置正确）。

## 5. 文件与数据

- 上传文件、处理产物均在 `STORAGE_ROOT` 下按子目录保存，原文件与产区分开；
- 数据库文件、存储目录必须纳入备份；
- 建议定期备份 `doculab.db`（或 PostgreSQL dump）与 `storage/`；
- 部署过程与启动脚本均不覆盖用户已有数据。

## 6. 静态托管限制说明

如果比赛平台**只支持前端静态部署**，可以使用 `npm run build:browser` 生成 `frontend/dist-browser`，提供浏览器本地处理工作台，功能与限制见 [README](../README.md)。如果需要完整后端能力，则将默认的 `frontend/dist` 与 Python 后端同源部署，或正确配置 `/api` 与 `/health` 代理。

**不得将「浏览器本地版部署成功」表述为「完整后端版部署成功」**：完整后端能力依赖 Python 文档引擎、图表渲染、任务 Worker 和数据库。本地版可以实际处理文件和编辑图形，但不具备 Python 渲染、服务端账号和持久化等全部能力。

对于 Qoder Sites 等平台，应先在部署阶段确认其实际支持的后端能力（如 Functions/数据库/存储），再选择适配方式；本项目未在该平台执行部署验证。

## 7. 上线检查清单

- [ ] `.env` 已设置强随机 `SECRET_KEY`、`APP_ENV=production`
- [ ] 数据库迁移到最新版本，健康检查 database=ok
- [ ] `STORAGE_ROOT` 可写，健康检查 storage=ok
- [ ] HTTPS 与 CORS 域名正确
- [ ] 后端进程与 Worker 运行状态可监控
- [ ] 前端 `dist` 已由同源 Nginx 提供
- [ ] 备份策略已配置
