import io
import zipfile

from app.engines.document.applier import apply_format
from app.engines.document.parser import parse_document
from app.engines.document.rules import RuleSet
from tests.conftest import SAMPLES, ok, run_jobs_until, upload


def _ruleset():
    from app.engines.document.template_parser import parse_template

    return RuleSet.model_validate(parse_template((SAMPLES / "template_undergrad.docx").read_bytes())["rule_config"])


def test_apply_preserves_content_images_tables():
    data = (SAMPLES / "thesis_messy.docx").read_bytes()
    rs = _ruleset()
    new, report = apply_format(data, rs, "all")
    v = report["verification"]
    assert v["zip_ok"] and v["text_preserved"] and v["media_preserved"]
    assert v["images_before"] == v["images_after"] == 2
    assert v["tables_before"] == v["tables_after"] == 1
    assert report["remaining_diff_count"] == 0
    # output reparses cleanly
    p = parse_document(new)
    assert p["structure"]["stats"]["paragraphs"] > 20


def test_apply_headings_only():
    data = (SAMPLES / "thesis_messy.docx").read_bytes()
    rs = _ruleset()
    before = parse_document(data)["structure"]
    new, report = apply_format(data, rs, "headings")
    after = parse_document(new)["structure"]
    b_body = next(e for e in before["elements"] if e["element_type"] == "body")
    a_body = next(e for e in after["elements"] if e["element_id"] == b_body["element_id"])
    assert a_body["effective_style"]["font"] == b_body["effective_style"]["font"]
    b_h1 = next(e for e in before["elements"] if e["element_type"] == "heading_1" and e["recognition_confidence"] == "high")
    a_h1 = next(e for e in after["elements"] if e["element_id"] == b_h1["element_id"])
    assert a_h1["effective_style"]["font"]["size_pt"] == rs.styles["heading_1"].font.size_pt


def test_header_footer_preserved():
    data = (SAMPLES / "thesis_header_footer.docx").read_bytes()
    rs = _ruleset()
    new, _ = apply_format(data, rs, "all")
    with zipfile.ZipFile(io.BytesIO(new)) as zf:
        names = zf.namelist()
    assert any(n.startswith("word/header") for n in names)
    assert any(n.startswith("word/footer") for n in names)


def test_full_api_flow(auth):
    f = upload(auth, SAMPLES / "thesis_messy.docx")
    analysis = ok(auth.post(f"/api/v1/documents/{f['id']}/analyze"))
    assert analysis["structure"]["stats"]["headings"] >= 8
    structure = ok(auth.get(f"/api/v1/documents/{f['id']}/structure"))
    assert structure["elements"]
    styles = ok(auth.get(f"/api/v1/documents/{f['id']}/styles"))
    assert styles["defined_styles"]

    templates = ok(auth.get("/api/v1/templates"))
    builtin = next(t for t in templates if t["is_builtin"] and "本科" in t["name"])
    diff = ok(auth.post(f"/api/v1/documents/{f['id']}/format/diff", json={"template_id": builtin["id"]}))
    assert diff["diff_count"] > 0
    assert all(d["current_value"] is not None and d["target_value"] is not None for d in diff["diffs"])

    applied = ok(auth.post(f"/api/v1/documents/{f['id']}/format/apply", json={"template_id": builtin["id"], "scope": "all"}))
    job = run_jobs_until(applied["job"]["id"])
    assert job["status"] == "SUCCEEDED", job["error_message"]
    out_id = job["result_data"]["output_file_id"]
    r = auth.get(f"/api/v1/files/{out_id}/download")
    assert r.status_code == 200
    reparsed = parse_document(r.content)
    assert reparsed["structure"]["stats"]["images"] == 2
    versions = ok(auth.get(f"/api/v1/documents/{f['id']}/versions"))
    assert len(versions) == 1
    assert versions[0]["output_file"]["id"] == out_id
    # original untouched
    orig = auth.get(f"/api/v1/files/{f['id']}/download").content
    assert orig == (SAMPLES / "thesis_messy.docx").read_bytes()


def test_manual_structure_correction(auth):
    f = upload(auth, SAMPLES / "thesis_messy.docx")
    ok(auth.post(f"/api/v1/documents/{f['id']}/analyze"))
    structure = ok(auth.get(f"/api/v1/documents/{f['id']}/structure"))
    body_el = next(e for e in structure["elements"] if e["element_type"] == "body")
    corrected = ok(auth.post(f"/api/v1/documents/{f['id']}/structure/correct", json={"element_id": body_el["element_id"], "element_type": "heading_2"}))
    el = next(e for e in corrected["elements"] if e["element_id"] == body_el["element_id"])
    assert el["element_type"] == "heading_2"
    assert el["recognition_basis"] == "用户人工修正"


def test_diff_requires_ruleset(auth):
    f = upload(auth, SAMPLES / "thesis_messy.docx")
    ok(auth.post(f"/api/v1/documents/{f['id']}/analyze"))
    r = auth.post(f"/api/v1/documents/{f['id']}/format/diff", json={})
    assert r.status_code == 422