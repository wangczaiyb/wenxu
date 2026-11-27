from tests.conftest import SAMPLES, ok, run_jobs_until, upload


def _create_and_run(auth, instruction, file_ids):
    task = ok(auth.post("/api/v1/agents/tasks", json={"instruction": instruction, "file_ids": file_ids}))
    job_id = task["job"]["id"]
    assert task["job"]["status"] == "WAITING_CONFIRMATION"
    assert task["run"]["execution_plan"]["steps"]
    ok(auth.post(f"/api/v1/agents/tasks/{job_id}/confirm"))
    job = run_jobs_until(job_id)
    events = ok(auth.get(f"/api/v1/agents/tasks/{job_id}/events"))
    events["events"] = [e for e in events["events"] if e.get("status") == "succeeded"]
    return task, job, events


def test_instruction_audit(auth):
    f = upload(auth, SAMPLES / "thesis_messy.docx")
    task, job, events = _create_and_run(auth, "分析这份论文的格式问题。", [f["id"]])
    assert job["status"] == "SUCCEEDED", job["error_message"]
    tools = [e["tool"] for e in events["events"]]
    assert "audit.run" in tools
    assert job["result_data"]["report_id"]


def test_instruction_template_extract(auth):
    f = upload(auth, SAMPLES / "template_undergrad.docx")
    task, job, events = _create_and_run(auth, "提取我上传模板的格式规范。", [f["id"]])
    assert job["status"] == "SUCCEEDED", job["error_message"]
    tools = [e["tool"] for e in events["events"]]
    assert tools == ["template.extract"]
    assert job["result_data"]["template_id"]


def test_instruction_format_by_template(auth):
    paper = upload(auth, SAMPLES / "thesis_messy.docx")
    template = upload(auth, SAMPLES / "template_undergrad.docx")
    task, job, events = _create_and_run(auth, "按照模板修改这篇论文。", [paper["id"], template["id"]])
    assert job["status"] == "SUCCEEDED", job["error_message"]
    tools = [e["tool"] for e in events["events"]]
    assert "template.extract" in tools and "format.apply" in tools and "export.document" in tools
    assert job["result_data"]["outputs"]
    out_id = job["result_data"]["outputs"][-1]
    r = auth.get(f"/api/v1/files/{out_id}/download")
    assert r.status_code == 200 and r.content[:2] == b"PK"


def test_instruction_chart_from_excel(auth):
    f = upload(auth, SAMPLES / "experiment_data.xlsx")
    task, job, events = _create_and_run(auth, "使用 Excel 数据生成柱状图。", [f["id"]])
    assert job["status"] == "SUCCEEDED", job["error_message"]
    tools = [e["tool"] for e in events["events"]]
    assert "data.profile" in tools and "chart.generate" in tools
    assert job["result_data"]["outputs"]


def test_instruction_three_line(auth):
    f = upload(auth, SAMPLES / "thesis_messy.docx")
    task, job, events = _create_and_run(auth, "将这份表格转换为三线表。", [f["id"]])
    assert job["status"] == "SUCCEEDED", job["error_message"]
    tools = [e["tool"] for e in events["events"]]
    assert "table.convert" in tools


def test_instruction_numbering_check(auth):
    f = upload(auth, SAMPLES / "thesis_messy.docx")
    task, job, events = _create_and_run(auth, "检查全文的图表编号。", [f["id"]])
    assert job["status"] == "SUCCEEDED", job["error_message"]
    tools = [e["tool"] for e in events["events"]]
    assert tools == ["audit.run"]


def test_explicit_style_instruction(auth):
    f = upload(auth, SAMPLES / "thesis_messy.docx")
    task, job, events = _create_and_run(auth, "将这篇论文的一级标题改为黑体三号居中，正文设置为宋体小四，1.5倍行距。", [f["id"]])
    assert job["status"] == "SUCCEEDED", job["error_message"]
    plan = task["run"]["execution_plan"]
    apply_step = next(s for s in plan["steps"] if s["tool"] == "format.apply")
    styles = apply_step["params"]["ruleset"]["styles"]
    assert styles["heading_1"]["font"]["east_asia"] == "黑体"
    assert styles["heading_1"]["font"]["size_pt"] == 16
    assert styles["heading_1"]["paragraph"]["alignment"] == "center"
    assert styles["body"]["font"]["size_pt"] == 12
    assert styles["body"]["paragraph"]["line_spacing_multiple"] == 1.5


def test_cancel_task(auth):
    f = upload(auth, SAMPLES / "thesis_messy.docx")
    task = ok(auth.post("/api/v1/agents/tasks", json={"instruction": "检查这份论文", "file_ids": [f["id"]]}))
    job_id = task["job"]["id"]
    ok(auth.post(f"/api/v1/agents/tasks/{job_id}/cancel"))
    data = ok(auth.get(f"/api/v1/agents/tasks/{job_id}"))
    assert data["job"]["status"] == "CANCELLED"
    r = auth.post(f"/api/v1/agents/tasks/{job_id}/confirm")
    assert r.status_code == 400


def test_llm_not_configured_status(auth):
    status = ok(auth.get("/api/v1/agents/status"))
    assert status["configured"] is False
    assert "未配置" in status["notice"]


def test_unregistered_tool_rejected():
    from app.agents.tools.registry import validate_tool_params
    import pytest

    with pytest.raises(ValueError):
        validate_tool_params("shell.exec", {"cmd": "rm -rf /"})


def test_task_history_and_isolation(auth, other_client):
    f = upload(auth, SAMPLES / "thesis_messy.docx")
    task = ok(auth.post("/api/v1/agents/tasks", json={"instruction": "检查论文", "file_ids": [f["id"]]}))
    history = ok(auth.get("/api/v1/agents/tasks"))
    assert any(t["job"]["id"] == task["job"]["id"] for t in history)
    assert other_client.get(f"/api/v1/agents/tasks/{task['job']['id']}").status_code == 403