# 文序 Wenxu 邮箱认证实现说明

## 1. 功能范围

文序使用真实服务端账号与会话，不使用模拟登录状态：

- 邮箱 + 密码注册，无需验证码、邮箱激活或 SMTP。
- 邮箱 + 密码登录；旧账号继续使用原邮箱和原密码。
- 服务端可撤销会话与 HttpOnly Cookie。
- 退出登录、禁用账号检查、受保护接口独立鉴权。
- 忘记密码与安全验证码重置；仅此流程依赖 SMTP。
- 验证码一次性消费、过期、失败次数与重发间隔限制。
- 基于数据库的注册、登录、发码和重置限流。
- 密码重置后撤销全部旧会话。
- 安全站内跳转，拒绝开放重定向。

## 2. 用户流程

### 注册

1. 用户输入邮箱、密码和确认密码。
2. 前端校验两次密码一致，后端校验邮箱格式与密码长度。
3. 服务端规范化邮箱、生成不冲突的用户名、保存 Argon2 密码哈希并创建用户。
4. 服务端建立可撤销会话，完整令牌只写入 HttpOnly Cookie。
5. 前端进入工作台或原站内目标。

新账号的 `email_verified=false`，不会伪造邮箱已验证。注册接口不读取邮件配置，也不会发送邮件。旧注册接口中的 `code`、`username` 字段不再接受。

### 登录

- 仅支持邮箱和密码，不支持用户名登录。
- 邮箱统一 trim 并转为小写；数据库查询不区分历史邮箱大小写。
- 登录失败统一返回“邮箱或密码错误”，避免过度暴露账号存在性。
- 禁用账号不能登录，已有会话也会在后续受保护请求中被拒绝。
- `email_verified` 不影响正常登录，仅用于记录邮箱验证历史。
- 成功后建立新的服务端会话并设置 Cookie。

### 忘记密码与重置

1. 前端读取 `/health.mail_configured`；未配置 SMTP 时隐藏或禁用入口并明确说明不可用。
2. 用户提交注册邮箱，服务端发送用途为 `reset` 的一次性验证码。
3. 用户提交邮箱、验证码和新密码。
4. 服务端更新 Argon2 密码哈希，将邮箱标记为已验证，并撤销该用户全部旧会话。
5. 用户使用新密码重新登录。

SMTP 未配置只阻止找回密码，不影响注册、登录和其他业务功能。

## 3. 接口

Base URL：`/api/v1`

| 方法 | 路径 | 请求体 |
|---|---|---|
| POST | `/auth/send-code` | `{email, purpose: "reset"}` |
| POST | `/auth/register` | `{email, password}` |
| POST | `/auth/login` | `{email, password}` |
| POST | `/auth/logout` | 无 |
| GET | `/auth/me` | 无 |
| POST | `/auth/reset-password` | `{email, code, password}` |

注册和登录成功响应：

```json
{
  "success": true,
  "code": 0,
  "message": "登录成功",
  "data": {
    "user": {
      "id": "…",
      "username": "…",
      "email": "user@example.com",
      "email_verified": false,
      "created_at": "2026-11-27T00:00:00"
    }
  }
}
```

响应体不包含密码、密码哈希或完整 JWT。未携带令牌调用 `/auth/me` 返回 `200` 且 `data=null`；携带无效或过期令牌返回 401。

## 4. 安全设计

### 密码与账号

- 密码使用 Argon2 哈希，兼容现有密码校验逻辑。
- 密码不写入 localStorage、sessionStorage、URL 或日志。
- 邮箱规范化后通过 `lower(email)` 唯一索引防止重复与大小写绕过。
- 并发注册由数据库约束保证唯一性，冲突返回统一错误，不删除或合并账号。
- `users.is_disabled` 为增量新增字段，默认 `false`，不重建用户表。

### 验证码（仅找回密码）

- 6 位数字，默认 600 秒有效。
- 仅存储带服务端密钥的 HMAC-SHA256 摘要。
- 使用条件更新原子消费，避免并发重复使用。
- 默认最多尝试 5 次。
- 默认重发间隔 60 秒；重发生成新码并使旧码失效。
- 邮件发送失败时不返回发送成功，不使用万能验证码。

### 会话

- JWT 包含用户 `sub` 和会话 `sid`。
- 服务端保存令牌哈希、过期时间与撤销状态。
- 每次受保护请求同时校验 JWT、服务端会话与账号禁用状态。
- Cookie：`HttpOnly`、`SameSite=Lax`、`Path=/`；生产环境增加 `Secure`。
- 默认会话有效期 7 天。
- 退出登录撤销当前会话；密码重置撤销该用户全部会话。

### 限流

- 基于数据库原子 upsert，按 IP 与身份维度计数。
- 默认窗口 900 秒，最多 10 次。
- 登录失败计入同一窗口，成功注册/登录会清除对应计数。

### 路由与授权

- 前端未登录访问工作空间跳转到 `/login?redirect=原路径`。
- 登录后只返回站内安全路径。
- 后端接口独立执行鉴权，不依赖前端路由守卫。
- 不重新开启演示模式规避注册或登录。

## 5. SMTP 配置（仅找回密码）

在项目根目录 `.env` 或 `backend/.env` 配置：

```dotenv
APP_ENV=production
DEMO_MODE=false
SECRET_KEY=replace-with-a-long-random-secret

SMTP_HOST=smtp.example.com
SMTP_PORT=587
SMTP_USERNAME=your-smtp-user
SMTP_PASSWORD=your-smtp-password
SMTP_FROM_EMAIL=文序 <noreply@example.com>
SMTP_USE_TLS=true
SMTP_TIMEOUT_SECONDS=15
```

- 端口 465 使用 SMTP_SSL；其他端口按 `SMTP_USE_TLS` 决定是否 STARTTLS。
- `SMTP_HOST` 与 `SMTP_FROM_EMAIL` 是找回密码邮件就绪的必要条件。
- 邮件未配置时，发码和重置接口返回 503“邮件服务未配置”；注册和登录仍可正常使用。
- 未购买、注册或开通任何第三方邮件服务。
- 已用本地 SMTP 接收器验证真实发送与中文邮件编码；未验证外部生产 SMTP 服务商。

## 6. 数据库迁移与旧账号兼容

认证相关增量迁移：

- `c3f8a1d2e6b7_add_real_email_auth.py`：新增 `users.email_verified`、`lower(email)` 唯一索引、`auth_sessions`、`email_verification_codes`、`auth_rate_limits`。
- `d4e7f8a9b0c1_add_user_disabled_flag.py`：仅新增 `users.is_disabled`，默认 `false`。

兼容规则：

- 保留原有用户、用户名、邮箱、密码哈希与业务数据。
- 旧账号继续使用原邮箱和原密码登录，不重置或统一修改密码。
- 历史 `email_verified=true` 保留；新注册账号为 `false`。
- 用户名仅作为历史资料保留，不再是登录凭据。
- 若历史邮箱存在仅大小写不同的冲突，迁移会拒绝执行并报告，不静默删除或合并。
- 升级前备份数据库，只执行 Alembic 增量升级，不删除或重建数据库。

测试使用独立临时 SQLite 数据库，不向业务库写入测试账号或验证码。

## 7. 主要代码

- `backend/app/api/v1/auth.py`
- `backend/app/services/auth.py`
- `backend/app/services/mail.py`
- `backend/app/api/deps.py`
- `backend/app/core/config.py`
- `backend/app/models/__init__.py`
- `backend/app/schemas/common.py`
- `frontend/src/views/auth/AuthView.vue`
- `frontend/src/stores/auth.ts`
- `frontend/src/router/index.ts`
- `frontend/src/router/redirect.ts`

## 8. 验证结果

- 认证专项测试：22 项通过。
- 完整后端测试：253 项通过。
- 前端单元测试：18 项通过；TypeScript 检查与生产构建通过。
- 覆盖 SMTP 未配置注册登录、真实会话、Cookie 属性、旧账号兼容、禁用账号、并发唯一性、找回密码安全、限流、不明文存储、生产演示模式限制与科学编辑器回归。
- 浏览器验收结果见 `docs/UI_REDESIGN_VERIFICATION.md`。
