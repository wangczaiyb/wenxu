# 文序 Wenxu

**让文档有序，让研究清晰。**

文序整合论文文档处理、科研绘图、流程图、论文配图、三线表与数据分析。

[下载安装包](https://github.com/wangczaiyb/wenxu/releases) · [图文使用手册](docs/USER_MANUAL.md)

![文序首页](docs/manual/images/01-home.png)

## Windows 本地运行版

在 Releases 中下载 **Wenxu-1.0.0-windows-x64.zip**，完整解压后双击 `start.bat`。首次自动初始化，也可先运行 `install.bat`。关闭使用 `stop.bat`。

安装包内置 Python 和前端，不需要安装 Python、Node.js 或 Git。适用于 Windows 10/11 x64，只监听本机。默认地址为 `http://127.0.0.1:8765`，端口占用时依次使用8766至8775。

账号、项目、上传、导出和配置保存于 `%LOCALAPPDATA%\Wenxu`。更新时先关闭程序，再解压新版本，保留此用户数据目录。安装包的详细说明见 [本地版使用说明](packaging/windows/README.md)。

## 从源码运行

准备 Python 3.13、Node.js 24 和 Git。在 PowerShell 中执行：

```powershell
git clone https://github.com/wangczaiyb/wenxu.git Wenxu
cd Wenxu
py -3.13 -m venv backend/.venv
.\backend\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt -c backend/constraints.txt
cd frontend
npm ci
cd ..
.\start.bat
```

源码模式打开 `http://localhost:5173`，API 位于 `http://127.0.0.1:8000`。以后使用根目录的 `start.bat`、`stop.bat` 启停。首次启动会创建本机配置、随机密钥和数据库，不附带开发者账号。

已有 Python 虚拟环境与前端依赖的 Linux/macOS 环境可运行 `bash scripts/dev.sh`，关闭使用 `bash scripts/stop.sh`；需要检查本机字体可用性。

## 功能

| 模块 | 主要功能 |
|---|---|
| 文档处理 | DOCX结构识别、格式规则、差异检查、处理与导出 |
| 科研绘图 | CSV/XLSX导入、字段映射、13类图表、多面板、SVG/PNG/PDF/TIFF |
| 流程图 | 节点与连线编辑、分组、自动布局、保存恢复、SVG/PNG/PDF |
| 论文配图 | 方法模块与关系、规则构图、矢量图及提示词导出 |
| 三线表 | 从文档或Excel选择表格、调整格式并导出DOCX |
| 数据分析 | 字段画像、描述统计、相关性与数据分布 |

注册使用邮箱和密码，无需注册验证码。SMTP仅用于找回密码等邮件流程。

![科研绘图工作台](docs/manual/images/06-chart.png)

## 浏览器本地处理模式

无需后端、账号或数据库，文件在当前页面内存处理，刷新后清空。支持本地文档处理、5类图表、流程图编辑、规则配图和表格处理；功能范围小于完整后端版。

```powershell
cd frontend
npm ci
npm run dev -- --mode browser
```

静态构建执行 `npm run build:browser`，发布目录为 `frontend/dist-browser`，托管时配置SPA路由回退。

## 使用示例

1. 完整版注册登录，浏览器版直接进入工作台。
2. 导入 [growth.csv](docs/manual/examples/growth.csv)。
3. 在科研绘图中将 `Time` 设为横轴，`Control`、`Treatment` 设为数据系列。
4. 配置图表类型、标题、配色与图例，生成并下载。
5. 文档与Excel操作样例在 `samples`；详细图解见 [使用手册](docs/USER_MANUAL.md)。

## AI 与配置

本地完整版可在设置页配置兼容 Chat Completions 的模型地址、模型名称和密钥。核心文档、图表和规则配图不需要外部模型。AI位图生成仅预留接口，尚未接入图片供应商。

源码配置参考 `.env.example`。真实密钥、数据库和用户文件不进入Git。请保管好自己的用户数据目录。

## 项目目录

```text
backend/app/          后端API、业务引擎、存储、模型与Worker
backend/migrations/   数据库增量迁移
frontend/src/         前端页面和浏览器本地处理源码
frontend/public/      品牌、运行资源和第三方组件
scripts/              源码启停、数据库初始化、安装包构建
packaging/windows/    Windows本地版启动器和使用说明
docs/USER_MANUAL.md   图文使用手册
docs/manual/          手册配图与操作示例
samples/              手册使用的文档和数据
```

第三方组件保留各自许可证，见 [第三方说明](docs/THIRD_PARTY_NOTICES.md)。
