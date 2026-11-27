"""Agent Orchestrator: executes confirmed plans through registered tools only."""
import logging
from datetime import datetime, timezone

from sqlalchemy.orm.attributes import flag_modified

from app.agents.tools.registry import TOOL_REGISTRY, validate_tool_params
from app.core.config import settings
from app.models import AgentRun, File, Job, User, utcnow
from app.services.jobs import create_job, mark_failed, mark_success
from app.workers.executors import execute_job

logger = logging.getLogger("doculab.agent")


def _event(run: AgentRun, db, step: int, tool: str, status: str, summary: str, detail: dict | None = None):
    events = list(run.events or [])
    events.append({
        "ts": datetime.now(timezone.utc).isoformat(),
        "step": step,
        "tool": tool,
        "status": status,
        "summary": summary,
        "detail": detail or {},
    })
    run.events = events
    flag_modified(run, "events")
    db.commit()


def _resolve_ruleset_for_agent(db, user, params: dict):
    from app.api.v1.documents import _resolve_ruleset

    return _resolve_ruleset(db, user, params.get("ruleset"), params.get("template_id"))


def _auto_chart_fields(db, user, file: File, spec: dict) -> dict:
    from app.engines.data.profile import load_dataframe, list_sheets
    from app.infrastructure.storage import local as storage
    import pandas as pd

    raw = storage.read_bytes(file.storage_key)
    ext = "." + file.original_name.rsplit(".", 1)[-1].lower()
    sheets = list_sheets(raw) if ext == ".xlsx" else None
    df = load_dataframe(raw, ext, spec.get("source_sheet") or (sheets[0] if sheets else None))
    numeric = df.select_dtypes(include=["number"]).columns.tolist()
    text_cols = [c for c in df.columns if c not in numeric]
    if not numeric:
        raise ValueError("数据中没有数值字段，无法绘图")
    spec = dict(spec)
    ct = spec["chart_type"]
    if ct == "scatter":
        if len(numeric) < 2:
            raise ValueError("散点图需要至少两个数值字段")
        spec["x_field"] = numeric[0]
        spec["y_fields"] = [numeric[1]]
        spec["group_field"] = text_cols[0] if text_cols else None
    elif ct == "heatmap":
        spec["y_fields"] = numeric[:10]
        spec["x_field"] = text_cols[0] if text_cols else None
    elif ct == "box":
        spec["y_fields"] = [numeric[0]]
        spec["group_field"] = text_cols[0] if text_cols else None
    else:
        spec["x_field"] = text_cols[0] if text_cols else None
        spec["y_fields"] = numeric[:4]
    if not spec.get("title"):
        spec["title"] = spec.get("chart_name", "")
    return spec


def _run_sync_tool(db, user, job, tool: str, params: dict, context: dict) -> dict:
    from app.engines.data.profile import list_sheets, load_dataframe, profile_dataframe
    from app.engines.document.diff import compute_diff
    from app.engines.document.parser import parse_document
    from app.engines.document.template_parser import parse_template
    from app.infrastructure.storage import local as storage
    from app.models import DocumentAnalysis, Template, TemplateVersion
    from sqlalchemy import select

    if tool == "document.inspect":
        f = db.get(File, params["file_id"])
        parsed = parse_document(storage.read_bytes(f.storage_key))
        existing = db.scalar(select(DocumentAnalysis).where(DocumentAnalysis.file_id == f.id).order_by(DocumentAnalysis.created_at.desc()))
        if existing:
            existing.structure, existing.styles = parsed["structure"], parsed["styles"]
        else:
            db.add(DocumentAnalysis(file_id=f.id, structure=parsed["structure"], styles=parsed["styles"]))
        db.commit()
        return {"stats": parsed["structure"]["stats"], "page": parsed["structure"]["page"], "summary": f"识别到 {parsed['structure']['stats']['paragraphs']} 个段落、{parsed['structure']['stats']['headings']} 个标题、{parsed['structure']['stats']['tables']} 个表格"}

    if tool == "template.extract":
        f = db.get(File, params["file_id"])
        result = parse_template(storage.read_bytes(f.storage_key), params.get("name") or f.original_name)
        t = Template(owner_id=user.id, name=params.get("name") or f.original_name.rsplit(".", 1)[0], category=params.get("category", "undergraduate"), description="Agent 自动提取", current_version=1)
        db.add(t)
        db.flush()
        db.add(TemplateVersion(template_id=t.id, version=1, rule_config=result["rule_config"], source_file_id=f.id, confidence_report=result["confidence_report"]))
        db.commit()
        explicit = sum(1 for v in result["confidence_report"].values() if v.get("status") == "explicit")
        return {"template_id": t.id, "rule_config": result["rule_config"], "summary": f"模板规范已提取并保存（{explicit} 项明确识别），template_id={t.id}"}

    if tool == "format.diff":
        f = db.get(File, params["file_id"])
        ruleset = _resolve_ruleset_for_agent(db, user, params)
        analysis = db.scalar(select(DocumentAnalysis).where(DocumentAnalysis.file_id == f.id).order_by(DocumentAnalysis.created_at.desc()))
        if not analysis:
            parsed = parse_document(storage.read_bytes(f.storage_key))
            analysis = DocumentAnalysis(file_id=f.id, structure=parsed["structure"], styles=parsed["styles"])
            db.add(analysis)
            db.commit()
        result = compute_diff(analysis.structure, ruleset, params.get("scope", "all"))
        return {"diff_count": result["diff_count"], "high_count": result["high_count"], "diffs": result["diffs"][:50], "summary": f"发现 {result['diff_count']} 处格式差异（高优先级 {result['high_count']} 处）"}

    if tool == "data.profile":
        f = db.get(File, params["file_id"])
        raw = storage.read_bytes(f.storage_key)
        ext = "." + f.original_name.rsplit(".", 1)[-1].lower()
        sheets = list_sheets(raw) if ext == ".xlsx" else None
        df = load_dataframe(raw, ext, params.get("sheet"))
        result = profile_dataframe(df, sheets, params.get("sheet"))
        result["preview_rows"] = result["preview_rows"][:10]
        result["summary"] = f"数据共 {result['row_count']} 行 {result['col_count']} 列，缺失值 {result['total_missing']} 个，数值字段 {len(result['numeric_stats'])} 个"
        return result

    if tool == "export.document":
        f = db.get(File, params["file_id"])
        return {"file_id": f.id, "file_name": f.original_name, "download_url": f"/api/v1/files/{f.id}/download", "summary": f"文件「{f.original_name}」已可下载"}

    raise ValueError(f"未实现的同步工具: {tool}")


def execute_agent_job(db, job: Job) -> dict:
    run = db.query(AgentRun).filter(AgentRun.job_id == job.id).first()
    user = db.get(User, job.user_id)
    plan = (job.input_data or {}).get("plan") or {}
    steps = plan.get("steps", [])
    context: dict = {"outputs": [], "template_id": None, "last_file_id": None}
    step_results = []

    for i, step in enumerate(steps):
        tool = step["tool"]
        params = dict(step.get("params") or {})
        job.progress = int(5 + 90 * i / max(len(steps), 1))
        db.commit()
        _event(run, db, i + 1, tool, "running", step.get("description", tool))
        try:
            # resolve dynamic references
            if params.get("__template_from_step__") is not None:
                if not context["template_id"]:
                    raise ValueError("前置模板提取步骤未产出模板")
                params["template_id"] = context["template_id"]
            if params.get("__from_previous_output__"):
                if not context["last_file_id"]:
                    raise ValueError("前置步骤未产出文件")
                params = {"file_id": context["last_file_id"]}
            if params.get("__auto_fields__"):
                f = db.get(File, params["source_file_id"])
                params["spec"] = _auto_chart_fields(db, user, f, params["spec"])
            params = {k: v for k, v in params.items() if not k.startswith("__")}

            meta = TOOL_REGISTRY[tool]
            if meta["kind"] == "job":
                if tool == "format.apply":
                    ruleset = _resolve_ruleset_for_agent(db, user, params)
                    child_input = {"file_id": params["file_id"], "source_file_id": params["file_id"], "ruleset": ruleset.model_dump(exclude_none=True), "scope": params.get("scope", "all")}
                elif tool == "chart.generate":
                    child_input = {"source_file_id": params["source_file_id"], "spec": params["spec"]}
                elif tool == "table.convert":
                    child_input = {"file_id": params["file_id"], "table_index": params.get("table_index", 0), "sheet": params.get("sheet"), "config": params.get("config", {})}
                else:
                    child_input = {"file_id": params["file_id"]}
                validate_tool_params(tool, {k: v for k, v in params.items()})
                child = create_job(db, user, meta["job_type"], child_input, project_id=job.project_id, status="RUNNING")
                try:
                    result = execute_job(db, child)
                    db.refresh(child)
                    mark_success(db, child, result)
                except Exception as exc:
                    db.rollback()
                    child = db.get(Job, child.id)
                    mark_failed(db, child, str(exc))
                    raise
            else:
                validate_tool_params(tool, params)
                result = _run_sync_tool(db, user, job, tool, params, context)

            if result.get("template_id"):
                context["template_id"] = result["template_id"]
            for key in ("output_file_id", "file_id", "png_file_id"):
                if result.get(key):
                    context["last_file_id"] = result[key]
                    if result[key] not in context["outputs"]:
                        context["outputs"].append(result[key])
            if result.get("report_id"):
                context["report_id"] = result["report_id"]
            summary = result.get("summary") or "执行完成"
            slim = {k: v for k, v in result.items() if k not in ("diffs", "preview_rows", "rule_config", "histograms", "correlation")}
            _event(run, db, i + 1, tool, "succeeded", summary, slim)
            step_results.append({"step": i + 1, "tool": tool, "status": "succeeded", "summary": summary, "result": slim})
        except Exception as exc:
            logger.exception("agent step failed")
            _event(run, db, i + 1, tool, "failed", str(exc))
            step_results.append({"step": i + 1, "tool": tool, "status": "failed", "error": str(exc)})
            run.status = "failed"
            db.commit()
            raise RuntimeError(f"步骤 {i + 1} ({tool}) 失败: {exc}")

    # optional LLM enrichment, clearly labeled as suggestion
    ai_note = None
    if settings.llm_configured and context.get("report_id"):
        try:
            from app.infrastructure.llm.adapter import chat
            from app.models import AuditReport

            report = db.get(AuditReport, context["report_id"])
            sample = [f"{i['issue_type']}: {i['problem_description']}" for i in (report.issue_details or [])[:8]]
            content = chat([
                {"role": "system", "content": "你是学术写作助手。基于给定的确定性检查结果，用中文给出简短的改进建议（150字内）。明确这是建议而非权威结论，不要虚构数据。"},
                {"role": "user", "content": "检查结果：\n" + "\n".join(sample)},
            ])
            ai_note = {"label": "AI 建议（仅供参考）", "content": content}
            _event(run, db, len(steps) + 1, "llm.suggest", "succeeded", "AI 建议已生成（仅供参考）", ai_note)
        except Exception as exc:
            _event(run, db, len(steps) + 1, "llm.suggest", "skipped", f"AI 建议不可用: {exc}")

    run.status = "succeeded"
    db.commit()
    return {"steps": step_results, "outputs": context["outputs"], "report_id": context.get("report_id"), "template_id": context.get("template_id"), "ai_note": ai_note}