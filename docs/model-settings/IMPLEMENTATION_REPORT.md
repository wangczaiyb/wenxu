# 前端 AI 文本模型配置

完成日期：2026-11-26（Asia/Shanghai）。

## 使用方式

打开「设置」，在「AI 文本模型配置」中填写接口基础地址、模型ID和API Key。支持现有OpenAI兼容Chat Completions协议。

1. 打开启用开关，填写服务商提供的Base URL（不含`/chat/completions`）、模型名称和密钥。
2. 点击「测试连接」可以验证当前表单；会发送一条简短请求，可能产生服务商用量，不保存表单。
3. 点击「保存配置」立即生效，无需再重启；后端进程重启后仍会读取此设置。
4. 密钥留空沿用已保存密钥；更换接口地址必须重新输入对应密钥。保存后输入框清空，不回显密钥。
5. 停用AI后可以勾选「清除已保存密钥」并保存。本地矢量图、数据绘图和文档工具不受停用影响。

本次不接入图片模型。文本配置用于论文内容分析、配图提示词规划及原有AI建议功能。

## 保存与生效

- 配置为本机实例共享，保存到服务端`storage/settings/llm.json`，通过临时文件、flush/fsync及原子替换发布。
- 网页配置优先于`.env`中的`LLM_*`；没有网页配置文件时保持原环境配置方式。
- 密钥在请求中以SecretStr处理，不返回配置查询，也不写入浏览器localStorage/sessionStorage。文件权限保护服务端配置；本次未实现加密密钥库，请勿分享运行时存储目录。
- API、状态查询、论文配图、任务执行器和新进程统一读取有效配置，不仅修改前端指示灯。
- 损坏/不可读配置会停用AI，不悄悄回退并使用另一把旧密钥。
- 配置接口要求认证及本机请求；修改来源需匹配允许的本机前端Origin。当前演示模式使用现有演示账号，不新增账号角色系统。

## 接口

| 方法 | 路径 | 行为 |
|---|---|---|
| GET | `/api/v1/settings/llm` | 返回脱敏配置、启用状态、是否存在密钥和来源 |
| PUT | `/api/v1/settings/llm` | 保存并立即生效 |
| POST | `/api/v1/settings/llm/test` | 使用当前候选配置测试，不修改已保存配置 |

请求字段：`enabled`、`provider=openai_compatible`、`base_url`、`model`、`api_key`、`clear_api_key`。接口地址拒绝嵌入账号/密码、查询参数和片段。测试拒绝跟随重定向，错误响应不回显服务商原始正文或密钥；401/403/404/429、超时和响应结构不兼容均有明确反馈。

## 验证

使用独立SQLite和存储目录、5190前端、8023后端及8024本机模拟模型服务。**没有使用真实密钥或调用付费服务**，也没有为实际业务实例保存模拟配置。

| 检查 | 结果 | 证据 |
|---|---|---|
| 后端全量回归 | 239 passed，253 warnings | `pytest-final.log` |
| 新增模型配置测试 | 18项，包含脱敏、留空保留、变更目的地、禁用清除、错误/超时、权限及独立进程读取 | `backend/tests/test_llm_settings.py`，已包含在全量中 |
| 前端类型检查 | 通过 | 实际执行`npm run typecheck`，退出码0 |
| 生产构建 | 通过，29.60秒，独立输出目录 | `build.log` |
| 真实浏览器操作 | 6/6通过，页面异常0 | `browser-results.json`、`browser-verified.log` |
| 表单到分析引擎 | 保存配置→状态即时更新→论文配图启用模型→适配器调用→返回结构图 | 浏览器第5项；使用受控模拟响应，不代表外部模型质量验收 |
| 浏览器密钥持久化检查 | localStorage/sessionStorage均无测试密钥，保存后密码输入框清空 | 浏览器第2项 |

早期浏览器测试直接定位了Element Plus隐藏的原生checkbox/switch input，导致测试超时；已按用户实际可见的开关和标签操作重新验收。最终通过证据以`browser-verified.log`和`browser-results.json`为准。原“未配置”状态文案契约也保持兼容。

![设置页真实截图，使用模拟服务与虚假密钥](settings-1440.png)

## 涉及文件

- `backend/app/infrastructure/llm/configuration.py`：验证、持久化、脱敏、候选配置测试及统一调用。
- `backend/app/infrastructure/llm/adapter.py`、`backend/app/core/config.py`：现有调用和配置状态改为读取有效配置。
- `backend/app/api/v1/settings.py`、`backend/app/main.py`：配置API、本机访问检查及健康状态。
- `frontend/src/views/settings/SettingsView.vue`：完整配置表单、测试反馈、保存、未保存保护。
- `frontend/src/api/settings.ts`、`frontend/src/types/index.ts`：类型及接口。
- `frontend/src/layouts/AppLayout.vue`：保存后立即刷新AI状态。
- `backend/tests/test_llm_settings.py`：隔离回归测试。
- 本目录`server.py`、`serve_frontend.mjs`、`verify_browser.mjs`：可重跑隔离验收。

没有新增依赖、升级版本或数据库schema迁移。本次没有写入业务`.env`，实际使用时应在页面自行输入真实配置。
