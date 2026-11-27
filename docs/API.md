# 文序 Wenxu API 文档

Base URL：`/api/v1` ｜ 交互式文档：`http://127.0.0.1:8000/docs` ｜ 健康检查：`GET /health`

## 0. 约定

### 统一响应

```json
{
  "success": true,
  "code": 0,
  "message": "解析完成",
  "data": {},
  "request_id": "req_ab12cd34ef56"
}
```

错误响应 `success=false`，HTTP 状态码为 4xx/5xx，`code` 与之一致（业务错误默认 400）。

### 认证

- 默认 `DEMO_MODE=false`。免登录演示模式仅允许在 `APP_ENV=development` 且显式设置 `DEMO_MODE=true` 时使用；生产配置会拒绝开启演示模式；
- 登录或注册成功后，服务端设置 HttpOnly Cookie `doculab_token`（SameSite=Lax；生产环境 Secure）。响应体不返回完整令牌；
- 兼容 `Authorization: Bearer <token>`，但服务端仍会校验会话记录、过期时间与撤销状态；
- 未认证访问受保护接口返回 401；越权访问返回 403。公开首页调用 `GET /auth/me` 时，未携带令牌返回 `200` 且 `data=null`。

### 分页

当前版本列表接口返回最多 50–200 条（按业务定），不做分页参数。

---

## 1. 健康检查

`GET /health`（无需认证）

```json
{
  "status": "ok",
  "app": "文序",
  "version": "1.0.0",
  "database": "ok",
  "storage": "ok",
  "llm_configured": false,
  "mail_configured": false,
  "worker": "in-process",
  "demo_mode": false
}
```

---

## 2. 认证 Auth

| 方法 | 路径 | 说明 |
|---|---|---|
| POST | `/auth/send-code` | 发送找回密码一次性验证码 `{email, purpose: "reset"}` |
| POST | `/auth/register` | 注册 `{email, password}`，返回 `{user}` 并设置 Cookie；无需 SMTP |
| POST | `/auth/login` | 登录 `{email, password}`，返回 `{user}` 并设置 Cookie |
| POST | `/auth/logout` | 撤销当前服务端会话并清除 Cookie |
| GET | `/auth/me` | 当前用户；未携带令牌时返回 `data=null` |
| POST | `/auth/reset-password` | 重置密码 `{email, code, password}`，撤销该用户全部旧会话 |

用户对象：`{id, username, email, email_verified, created_at}`。新注册账号 `email_verified=false`，历史状态保留且不阻止登录；用户名仅作历史资料，不再作为登录凭据。密码使用 Argon2 哈希。找回密码验证码 10 分钟有效、只能使用一次，服务端仅保存 HMAC-SHA256 摘要。邮件未配置时仅发码和重置接口返回 503，注册与登录不受影响。

---

## 3. 工作台 Dashboard

`GET /dashboard/summary`

```json
{
  "projects": [Project],
  "files": [File],
  "jobs": [Job],
  "llm_configured": false
}
```

---

## 4. 项目 Projects

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/projects?q=&project_type=&status=` | 项目列表 |
| POST | `/projects` | 创建 `{name, project_type, description}` |
| GET | `/projects/{id}` | 返回 `{project, files[], jobs[]}` |
| PATCH | `/projects/{id}` | 更新名称/类型/描述/状态 |
| DELETE | `/projects/{id}` | 删除（存在进行中任务时 400） |

项目对象：`{id, name, project_type, description, status, file_count, created_at, updated_at}`。

---

## 5. 文件 Files

| 方法 | 路径 | 说明 |
|---|---|---|
| POST | `/files/upload` | multipart：`file` + 可选 `project_id` |
| GET | `/files?project_id=` | 文件列表（最多 200） |
| GET | `/files/{id}` | 文件元数据 |
| GET | `/files/{id}/download` | 下载（Content-Disposition attachment，UTF-8 文件名） |
| DELETE | `/files/{id}` | 删除（被引用时 400） |

文件对象：`{id, project_id, original_name, mime_type, file_size, sha256, source_file_id, created_at}`。

---

## 6. 文档工程 Documents

| 方法 | 路径 | 说明 |
|---|---|---|
| POST | `/documents/{file_id}/analyze` | 解析并保存分析结果，返回 `{analysis_id, structure, styles}` |
| GET | `/documents/{file_id}/structure` | 最近一次结构 |
| GET | `/documents/{file_id}/styles` | 最近一次样式摘要 |
| POST | `/documents/{file_id}/structure/correct` | 人工修正 `{element_id, element_type}` |
| POST | `/documents/{file_id}/format/diff` | 差异 `{ruleset?, template_id?, scope}` |
| POST | `/documents/{file_id}/format/apply` | 创建格式任务，返回 `{job}` |
| GET | `/documents/{file_id}/versions` | 处理版本列表 |

### structure 结构

```json
{
  "elements": [{
    "element_id": "p0",
    "element_type": "title | heading_1..3 | body | figure | figure_caption | table | table_caption | references | empty",
    "text": "...",
    "style_id": "Heading1",
    "effective_style": {
      "font": {"east_asia": "黑体", "latin": "Arial", "size_pt": 16.0, "bold": true, "italic": false, "color": null},
      "paragraph": {"alignment": "center", "line_spacing_multiple": 1.5, "before_pt": 18.0, "after_pt": 12.0, "first_line_indent_chars": null}
    },
    "has_complex_objects": false,
    "image_count": 0,
    "recognition_basis": "内置标题样式",
    "recognition_confidence": "high"
  }],
  "page": {"size": "A4", "orientation": "portrait", "margin_top_mm": 25, "margin_bottom_mm": 25, "margin_left_mm": 30, "margin_right_mm": 25},
  "media": ["word/media/image1.png"],
  "has_header": false,
  "has_footer": false,
  "stats": {"paragraphs": 27, "tables": 1, "images": 2, "headings": 9},
  "warnings": [],
  "preview_note": "结构化预览：按文档顺序呈现段落/表格/图片，不模拟 Word 精确分页"
}
```

未识别到的样式值为 `null`，前端显示「未知」。

### ruleset 片段

```json
{
  "name": "自定义规范",
  "page": {"size": "A4", "orientation": "portrait", "margin_top_mm": 25, "margin_bottom_mm": 25, "margin_left_mm": 30, "margin_right_mm": 25},
  "styles": {
    "heading_1": {
      "font": {"east_asia": "黑体", "latin": "Arial", "size_pt": 16, "bold": true},
      "paragraph": {"alignment": "center", "line_spacing_multiple": 1.5, "before_pt": 18, "after_pt": 12}
    }
  }
}
```

允许的样式目标：`title, heading_1..3, body, figure_caption, table_caption, table, references`。
段落的行距只能设置倍数或固定磅值之一；首行缩进只能设置字符或磅值之一（否则 422）。

### scope

`all | headings | body | captions | tables | references | title`

### diff 返回

```json
{
  "diff_count": 112,
  "checked_elements": 27,
  "high_count": 56,
  "diffs": [{
    "element_id": "p1",
    "paragraph_index": 1,
    "element_type": "heading_1",
    "text_preview": "1 绪论",
    "property": "size_pt",
    "property_label": "字号(pt)",
    "current_value": "14.0",
    "target_value": "16.0",
    "severity": "high",
    "suggested_action": "将字号(pt)设置为 16.0"
  }]
}
```

### 格式任务结果（format_apply）

```json
{
  "output_file_id": "...",
  "output_name": "thesis_messy_formatted_v1.docx",
  "version_id": "...",
  "version_number": 1,
  "report": {
    "modified": 41,
    "skipped": [],
    "scope": "all",
    "verification": {
      "zip_ok": true, "parts_preserved": true,
      "element_count_before": 27, "element_count_after": 27,
      "text_preserved": true,
      "images_before": 2, "images_after": 2,
      "tables_before": 1, "tables_after": 1,
      "media_preserved": true
    },
    "remaining_diff_count": 0
  }
}
```

---

## 7. 模板 Templates

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/templates?category=` | 内置 + 我的模板 |
| POST | `/templates` | 创建 `{name, category, description, rule_config}` |
| POST | `/templates/parse` | multipart：`file`、`name`、`category`、`save`；返回 `{parsed, saved_template}` |
| GET | `/templates/{id}` | 返回 `{template, rule_config, confidence_report}` |
| GET | `/templates/{id}/rules` | 返回 `{current_version, rule_config, versions[]}` |
| PUT | `/templates/{id}/rules` | 保存新版本 `{rule_config}` |
| POST | `/templates/{id}/copy` | 复制为我的模板 |
| DELETE | `/templates/{id}` | 删除（内置 400） |

分类：`undergraduate, master, sci, chinese_academic, math_modeling, startup_plan, business_plan, competition, lab_report`。

confidence_report 每项 `{status: explicit|inferred|missing, source, detail?}`。

---

## 8. 科研绘图 Charts

| 方法 | 路径 | 说明 |
|---|---|---|
| POST | `/charts/data/profile` | `{file_id, sheet?}` 数据画像 |
| POST | `/charts/generate` | `{source_file_id, spec, chart_id?, project_id?}` → `{job}` |
| GET | `/charts?project_id=` | 图表列表 |
| GET | `/charts/{id}` | 图表详情 |
| PUT | `/charts/{id}` | 重新生成 `{spec}` → `{job}` |
| GET | `/charts/{id}/preview` | 内联 PNG |
| POST | `/charts/{id}/export` | `{format: "svg"|"png"|"pdf"|"tiff"}` → `{file_id, file_name, download_url}` |
| DELETE | `/charts/{id}` | 删除图表及导出文件 |
| GET | `/charts/themes` | 内置 + 自定义主题 |
| POST | `/charts/themes` | 创建主题 `{name, config}` |
| DELETE | `/charts/themes/{id}` | 删除自定义主题 |

### ChartSpec

```json
{
  "chart_name": "未命名图表",
  "chart_type": "bar | line | scatter | box | heatmap | violin | errorbar | correlation | roc | pr | confusion | survival | multi",
  "source_sheet": "月度能耗",
  "x_field": "月份",
  "y_fields": ["教学楼", "宿舍区"],
  "group_field": null,
  "theme_id": "sci_blue",
  "theme_overrides": {},
  "width_in": 8, "height_in": 5, "dpi": 300,
  "title": "", "x_label": "", "y_label": "",
  "legend_show": true, "grid_show": true,
  "bar_mode": "grouped", "bar_labels": false, "error_bars": false,
  "line_marker": true,
  "point_size": 36, "point_alpha": 0.85,
  "heatmap_annotate": true, "heatmap_cmap": "Blues",
  "box_show_outliers": true,
  "title_size": null, "axis_label_size": null, "tick_label_size": null, "legend_fontsize": null,
  "x_rotation": null, "x_range": [null, null], "y_range": [null, null],
  "x_format": "", "y_format": "", "axis_linewidth": null, "tick_length": null,
  "tick_direction": "out", "show_left_spine": true, "show_bottom_spine": true,
  "show_top_spine": null, "show_right_spine": null, "grid_axis": "both",
  "legend_ncol": 1, "legend_frame": false, "legend_marker_scale": 1,
  "legend_title": "", "legend_labelspacing": 0.4, "legend_columnspacing": 1,
  "error_type": "sd", "show_n": false, "data_labels": false,
  "significance_pairs": [{"group1": "1月", "group2": "6月"}], "sig_style": "stars",
  "panels": [{"chart_type": "bar", "x_field": "月份", "y_fields": ["教学楼"], "group_field": null, "title": "A. Monthly"}],
  "panel_layout": "auto | 1x2 | 1x3 | 2x2", "panel_letters": true, "share_axes": false
}
```

- 主题：`nature, biomedical, cs, engineering, mono, colorblind`，兼容旧 `sci_blue, bio_soft, business`；
- ROC/PR 用 `x_field` 表示真值（0/1），`y_fields[0]` 表示预测分数；混淆矩阵用 `x_field` 真值、`y_fields[0]` 预测；生存曲线用 `x_field` 时间、`y_fields[0]` 事件（0/1）；
- `multi` 通过 `panels` 定义子图，最多 4 个；多面板标题中的 `A.` 前缀在 `panel_letters=true` 时自动去除。

约束：bar/line/scatter/box 至少一个 Y 字段；scatter 必须有 X 字段且仅一个 Y 字段。非法 spec 返回 422。

### 数据画像 profile

```json
{
  "sheet_names": ["月度能耗"],
  "active_sheet": "月度能耗",
  "row_count": 12, "col_count": 4,
  "fields": [{"name": "月份", "dtype": "text|numeric|datetime", "missing": 0, "unique": 12, "sample": ["1月","2月","3月"]}],
  "preview_columns": ["月份", "教学楼", "宿舍区", "实验楼"],
  "preview_rows": [["1月", 871, 1188.0, 1781]],
  "preview_row_limit": 50,
  "total_missing": 1,
  "numeric_stats": {"教学楼": {"count": 12, "mean": ..., "std": ..., "min": ..., "median": ..., "max": ...}},
  "correlation": {"fields": ["教学楼", "宿舍区", "实验楼"], "matrix": [[1.0, ...]]},
  "histograms": {"教学楼": {"counts": [..], "edges": [..]}}
}
```

### 图表任务结果

```json
{
  "chart_id": "...",
  "svg_file_id": "...", "png_file_id": "...", "pdf_file_id": "...", "tiff_file_id": "...",
  "warnings": ["字段 宿舍区 存在 1 个缺失值，绘图时已剔除"],
  "data_rows": 12
}
```

---

## 9. 三线表 Tables

| 方法 | 路径 | 说明 |
|---|---|---|
| POST | `/tables/parse` | `{file_id, sheet?}`；DOCX 返回表格元素数组，XLSX 返回 `{sheets, tables}` |
| POST | `/tables/three-line` | `{file_id, table_index?, sheet?, config}` → `{job}` |
| POST | `/tables/export` | `{output_file_id}` → 下载信息 |

### ThreeLineConfig

```json
{
  "top_border_pt": 1.5, "header_border_pt": 0.75, "bottom_border_pt": 1.5,
  "font_cn": "宋体", "font_en": "Times New Roman", "size_pt": 10.5,
  "header_bold": true, "alignment": "center", "numeric_alignment": "center",
  "width_pct": 100, "cell_margin_pt": 3, "number_precision": null, "caption": ""
}
```

任务结果：`{output_file_id, output_name, report: {table_index, rows, cells}}`。

---

## 10. 质量检查 Audits

| 方法 | 路径 | 说明 |
|---|---|---|
| POST | `/audits/run` | `{file_id, audit_type}` → `{job}` |
| GET | `/audits` | 最近 50 份报告 |
| GET | `/audits/{id}` | `{report, issues[]}` |
| GET | `/audits/{id}/issues?severity=&status=` | 问题筛选 |
| POST | `/audits/{id}/issues/{issue_id}/fix` | 确认修复，生成新文件 |
| POST | `/audits/{id}/issues/{issue_id}/ignore` | 忽略 |
| GET | `/audits/{id}/export` | 导出 JSON 报告文件 |

### 报告对象

`{id, file_id, audit_type, issue_count, high_count, medium_count, low_count, fixed_count, ignored_count, pending_count, created_at}`

### 问题对象

```json
{
  "issue_id": "iss_ab12cd34ef",
  "issue_type": "extra_spaces | punctuation_mix | consecutive_punctuation | english_period | heading_level_skip | heading_sequence | figure_number_gap | figure_missing_citation | body_font_inconsistent ",
  "severity": "high|medium|low",
  "element_id": "p2",
  "paragraph_index": 2,
  "original_text": "...",
  "problem_description": "存在连续多余空格",
  "suggestion": "将连续空格压缩为单个空格",
  "can_auto_fix": true,
  "fix_status": "pending|fixed|ignored",
  "fixed_file_id": null
}
```

修复返回 `{issue, output_file_id, download_url}`；不可自动修复返回 400。

### 检查任务结果

`{report_id, file_id, issue_count, checked_items, high_count, medium_count, low_count, auto_fixable, stats}`

---

## 11. AI 助手 Agents

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/agents/status` | `{configured, provider, model, base_url, notice}` |
| POST | `/agents/tasks` | `{instruction, file_ids[], project_id?}` → 计划任务（WAITING_CONFIRMATION） |
| GET | `/agents/tasks` | 任务历史（最多 50） |
| GET | `/agents/tasks/{job_id}` | `{job, run}` |
| POST | `/agents/tasks/{job_id}/confirm` | 确认并排队执行 |
| POST | `/agents/tasks/{job_id}/cancel` | 取消（待确认/排队） |
| GET | `/agents/tasks/{job_id}/events` | `{status, progress, events[], result_data, error_message}` |

### run.execution_plan

```json
{
  "instruction": "使用 Excel 数据生成柱状图。",
  "steps": [{"step": 1, "tool": "data.profile", "title": "...", "description": "...", "params": {"file_id": "..."}}],
  "notes": [],
  "planner": "deterministic-rules",
  "llm": {"configured": false, "notice": "模型未配置..."},
  "available_tools": ["document.inspect", "..."]
}
```

事件对象：`{ts, step, tool, status: running|succeeded|failed|skipped, summary, detail?}`。

已注册工具：`document.inspect, template.extract, format.diff, format.apply, chart.generate, table.convert, data.profile, audit.run, export.document`。

---

## 12. 流程图 Diagrams

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/diagrams` | 我的流程图 |
| POST | `/diagrams` | `{name, graph_data, project_id?}` |
| GET | `/diagrams/{id}` | 详情 |
| PUT | `/diagrams/{id}` | 更新 |
| DELETE | `/diagrams/{id}` | 删除 |
| POST | `/diagrams/export` | 服务端矢量 PDF 导出（ReportLab + SimHei） |

graph_data v2 结构：

```json
{
  "version": 2,
  "theme": "academic | engineering | minimal",
  "direction": "TB | LR | BT | RL",
  "nodes": [{
    "id": "n1", "type": "dl-process", "position": {"x": 120, "y": 80},
    "data": {"label": "处理步骤", "nodeType": "process", "width": 168, "height": 56,
             "subtitle": "", "fontSize": null, "bold": false,
             "fill": null, "stroke": null, "textColor": null}
  }],
  "edges": [{
    "id": "e1", "source": "n1", "target": "n2", "type": "dl",
    "label": "是", "sourceHandle": "bottom", "targetHandle": "top",
    "data": {"arrow": "end | both | none", "edgeStyle": "orthogonal | straight | bezier",
             "dashed": false, "color": null, "width": 1.4}
  }]
}
```

导出请求：`POST /api/v1/diagrams/export`，body `{name, theme, nodes, edges}`，返回 `application/pdf`（中文为可检索矢量文字）。空图或超过 200 节点 / 400 连线返回 422。

---

## 13. 任务 Jobs

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/jobs?project_id=&status=` | 任务列表（最多 100） |
| GET | `/jobs/{id}` | 任务详情 |
| POST | `/jobs/{id}/retry` | 重试（FAILED/CANCELLED） |
| POST | `/jobs/{id}/cancel` | 取消（QUEUED/WAITING_CONFIRMATION） |

任务对象：`{id, project_id, job_type, status, progress, result_data, error_message, retry_count, created_at, completed_at}`。

---

## 14. 错误码

| HTTP | 场景 |
|---|---|
| 400 | 业务校验失败（如模板不可改、问题不支持修复） |
| 401 | 未登录或令牌无效 |
| 403 | 越权访问 |
| 404 | 资源不存在 |
| 422 | 参数校验失败（Pydantic） |
| 500 | 服务器内部错误（统一兜底，不含堆栈） |
# 论文配图接口补充（2026-11-26）

新增接口沿用 `/api/v1`、当前账号认证及统一响应信封：

| 方法 | 路径 | 用途 |
|---|---|---|
| GET | `/figures/catalog` | 研究类型、构图、配色与真实模型配置状态 |
| POST | `/figures/extract` | multipart `file`；UTF-8 TXT / DOCX，最多5MB，返回前24000字及截断标志；不保存上传文件 |
| POST | `/figures/plan` | `FigureBrief` → 模块、版本化 GraphSpec、提示词、告警与质量检查 |
| POST | `/figures` | 保存方案；可选 `diagram_id` 更新当前账号已有的论文配图，保存输出尺寸及提示词 |

`FigureBrief` 支持 `title`、`paper_text`、`research_type`、`figure_type`、`palette`、`language`、`modules`、`connections` 和 `use_llm`。最多12个模块、40个自定义有向关系；关系使用从1开始的模块索引，`null` 请求建议关系，`[]` 表示无连线。非法编号、自环和重复连线会被拒绝。未配置模型时请求 AI 分析返回409，不以模拟结果代替；模型响应无效返回502。

保存参数为 `{brief, prompt, output: {width_mm, aspect, dpi}, diagram_id?, graph_data?}`。提供的图形必须通过 GraphSpec 校验，图形及方案保存在原 `diagrams` 表，方案元数据位于 `graph_data.figure_studio`；未增加表或迁移。`/diagrams/{id}`、原有列表和删除接口继续适用，读取/更新遵循账号所有权。

原 `POST /diagrams/export` 新增可选 `page_width_mm` 和 `page_aspect`，在固定物理页框内等比居中输出PDF；未提供时保留原导出方式。PNG、SVG在浏览器按相同预览场景输出。

