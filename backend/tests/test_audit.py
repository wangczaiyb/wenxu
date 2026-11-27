from app.engines.audit.checker import run_checks
from tests.conftest import SAMPLES, ok, run_jobs_until, upload


def test_deterministic_checks():
    res = run_checks((SAMPLES / "thesis_messy.docx").read_bytes())
    types = {i["issue_type"] for i in res["issues"]}
    assert "extra_spaces" in types
    assert "punctuation_mix" in types
    assert "consecutive_punctuation" in types
    assert "heading_number_gap" in types
    assert "figure_number_gap" in types
    assert "figure_missing_citation" in types or "figure_dangling_reference" in types
    assert "body_font_inconsistent" in types
    for i in res["issues"]:
        assert i["issue_id"] and i["severity"] in ("high", "medium", "low", "建议")
        assert i["problem_description"] and i["suggestion"]
        assert i["fix_status"] == "pending"


def test_audit_api_flow_with_fix(auth):
    f = upload(auth, SAMPLES / "thesis_messy.docx")
    created = ok(auth.post("/api/v1/audits/run", json={"file_id": f["id"]}))
    job = run_jobs_until(created["job"]["id"])
    assert job["status"] == "SUCCEEDED", job["error_message"]
    report_id = job["result_data"]["report_id"]
    report = ok(auth.get(f"/api/v1/audits/{report_id}"))
    assert report["report"]["issue_count"] > 0
    issues = report["issues"]
    fixable = next(i for i in issues if i["can_auto_fix"])
    fixed = ok(auth.post(f"/api/v1/audits/{report_id}/issues/{fixable['issue_id']}/fix"))
    assert fixed["issue"]["fix_status"] == "fixed"
    out_id = fixed["output_file_id"]
    r = auth.get(f"/api/v1/files/{out_id}/download")
    assert r.status_code == 200
    # re-audit the fixed file: fewer issues
    nf = ok(auth.get(f"/api/v1/files/{out_id}"))
    created2 = ok(auth.post("/api/v1/audits/run", json={"file_id": out_id}))
    job2 = run_jobs_until(created2["job"]["id"])
    assert job2["result_data"]["issue_count"] < report["report"]["issue_count"]
    # original untouched
    assert auth.get(f"/api/v1/files/{f['id']}/download").content == (SAMPLES / "thesis_messy.docx").read_bytes()


def test_ignore_issue(auth):
    f = upload(auth, SAMPLES / "thesis_messy.docx")
    created = ok(auth.post("/api/v1/audits/run", json={"file_id": f["id"]}))
    job = run_jobs_until(created["job"]["id"])
    report_id = job["result_data"]["report_id"]
    issues = ok(auth.get(f"/api/v1/audits/{report_id}/issues"))
    target = issues[0]
    ok(auth.post(f"/api/v1/audits/{report_id}/issues/{target['issue_id']}/ignore"))
    after = ok(auth.get(f"/api/v1/audits/{report_id}"))
    assert after["report"]["ignored_count"] == 1


def test_export_report(auth):
    f = upload(auth, SAMPLES / "thesis_messy.docx")
    created = ok(auth.post("/api/v1/audits/run", json={"file_id": f["id"]}))
    job = run_jobs_until(created["job"]["id"])
    report_id = job["result_data"]["report_id"]
    exp = ok(auth.get(f"/api/v1/audits/{report_id}/export"))
    r = auth.get(exp["download_url"])
    assert r.status_code == 200
    import json

    payload = json.loads(r.content)
    assert payload["report"]["issue_count"] > 0


def test_non_fixable_issue_rejected(auth):
    f = upload(auth, SAMPLES / "thesis_messy.docx")
    created = ok(auth.post("/api/v1/audits/run", json={"file_id": f["id"]}))
    job = run_jobs_until(created["job"]["id"])
    report_id = job["result_data"]["report_id"]
    issues = ok(auth.get(f"/api/v1/audits/{report_id}/issues"))
    non_fixable = next(i for i in issues if not i["can_auto_fix"])
    r = auth.post(f"/api/v1/audits/{report_id}/issues/{non_fixable['issue_id']}/fix")
    assert r.status_code == 400


def test_audit_isolation(auth, other_client):
    f = upload(auth, SAMPLES / "thesis_messy.docx")
    created = ok(auth.post("/api/v1/audits/run", json={"file_id": f["id"]}))
    job = run_jobs_until(created["job"]["id"])
    report_id = job["result_data"]["report_id"]
    assert other_client.get(f"/api/v1/audits/{report_id}").status_code == 403