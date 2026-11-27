from app.engines.document.template_parser import parse_template
from tests.conftest import SAMPLES, ok, upload


def test_three_templates_parse():
    for name in ("template_undergrad.docx", "template_sci.docx", "template_competition.docx"):
        result = parse_template((SAMPLES / name).read_bytes())
        report = result["confidence_report"]
        assert report["heading_1"]["status"] == "explicit"
        assert report["body"]["status"] == "explicit"
        assert report["page"]["status"] == "explicit"
        assert "rule_config" in result
        assert result["rule_config"]["styles"]["heading_1"]["font"]["size_pt"] > 0


def test_template_line_spacing_and_margins():
    result = parse_template((SAMPLES / "template_sci.docx").read_bytes())
    styles = result["rule_config"]["styles"]
    assert styles["body"]["paragraph"]["line_spacing_multiple"] == 2.0
    page = result["rule_config"]["page"]
    assert abs(page["margin_left_mm"] - 25.4) < 0.5


def test_confidence_report_statuses():
    result = parse_template((SAMPLES / "template_undergrad.docx").read_bytes())
    for target, info in result["confidence_report"].items():
        assert info["status"] in ("explicit", "inferred", "missing")
        assert info["source"]


def test_builtin_templates_listed(auth):
    templates = ok(auth.get("/api/v1/templates"))
    builtin = [t for t in templates if t["is_builtin"]]
    assert len(builtin) >= 3
    rules = ok(auth.get(f"/api/v1/templates/{builtin[0]['id']}/rules"))
    assert rules["rule_config"]["styles"]


def test_upload_parse_save_edit(auth):
    with open(SAMPLES / "template_undergrad.docx", "rb") as f:
        r = auth.post("/api/v1/templates/parse", files={"file": ("template_undergrad.docx", f)}, data={"name": "我的模板", "category": "undergraduate", "save": "true"})
    data = ok(r)
    assert data["parsed"]["confidence_report"]
    t = data["saved_template"]
    rules = ok(auth.get(f"/api/v1/templates/{t['id']}/rules"))
    cfg = rules["rule_config"]
    cfg["styles"]["heading_1"]["font"]["size_pt"] = 18
    updated = ok(auth.put(f"/api/v1/templates/{t['id']}/rules", json={"rule_config": cfg}))
    assert updated["template"]["current_version"] == 2
    assert updated["rule_config"]["styles"]["heading_1"]["font"]["size_pt"] == 18


def test_builtin_cannot_modify_but_can_copy(auth):
    templates = ok(auth.get("/api/v1/templates"))
    builtin = next(t for t in templates if t["is_builtin"])
    r = auth.put(f"/api/v1/templates/{builtin['id']}/rules", json={"rule_config": {"name": "hack"}})
    assert r.status_code == 400
    copy = ok(auth.post(f"/api/v1/templates/{builtin['id']}/copy"))
    assert copy["is_builtin"] is False
    ok(auth.delete(f"/api/v1/templates/{copy['id']}"))


def test_template_isolation(auth, other_client):
    with open(SAMPLES / "template_sci.docx", "rb") as f:
        r = auth.post("/api/v1/templates/parse", files={"file": ("template_sci.docx", f)}, data={"save": "true"})
    t = ok(r)["saved_template"]
    assert other_client.get(f"/api/v1/templates/{t['id']}").status_code == 403