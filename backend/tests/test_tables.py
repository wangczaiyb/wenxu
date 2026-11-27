import io
import zipfile

from lxml import etree

from app.engines.document.ooxml import qn
from app.engines.document.parser import parse_document
from app.engines.table.three_line import ThreeLineConfig, build_docx_from_rows, convert_docx_table
from tests.conftest import SAMPLES, ok, run_jobs_until, upload


def _borders(data):
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        root = etree.fromstring(zf.read("word/document.xml"))
    tbl = root.find(".//" + qn("w:tbl"))
    tb = tbl.find(".//" + qn("w:tblBorders"))
    return {b.tag.split("}")[1]: (b.get(qn("w:val")), b.get(qn("w:sz"))) for b in tb}


def test_docx_three_line_borders():
    data = (SAMPLES / "thesis_messy.docx").read_bytes()
    cfg = ThreeLineConfig(top_border_pt=1.5, header_border_pt=0.75, bottom_border_pt=1.5)
    new, report = convert_docx_table(data, 0, cfg)
    b = _borders(new)
    assert b["top"] == ("single", "12")
    assert b["bottom"] == ("single", "12")
    assert b["insideH"][0] == "nil" and b["insideV"][0] == "nil"
    assert b["left"][0] == "nil" and b["right"][0] == "nil"
    # header separator via first-row cell borders
    with zipfile.ZipFile(io.BytesIO(new)) as zf:
        root = etree.fromstring(zf.read("word/document.xml"))
    first_row = root.find(".//" + qn("w:tr"))
    tcb = first_row.find(".//" + qn("w:tcBorders"))
    bottom = tcb.find(qn("w:bottom"))
    assert bottom.get(qn("w:sz")) == "6"  # 0.75pt * 8


def test_content_unchanged():
    data = (SAMPLES / "thesis_messy.docx").read_bytes()
    before = parse_document(data)["structure"]
    new, _ = convert_docx_table(data, 0, ThreeLineConfig())
    after = parse_document(new)["structure"]
    t_before = next(e for e in before["elements"] if e["element_type"] == "table")
    t_after = next(e for e in after["elements"] if e["element_type"] == "table")
    assert t_before["rows_preview"] == t_after["rows_preview"]
    assert before["stats"]["paragraphs"] == after["stats"]["paragraphs"]


def test_excel_to_three_line():
    rows = [["方法", "MAE", "RMSE"], ["A", "1.23456", "2.34567"], ["B", "3.14159", "2.71828"]]
    data = build_docx_from_rows(rows, ThreeLineConfig(number_precision=2, caption="表1 示例"))
    p = parse_document(data)
    table = next(e for e in p["structure"]["elements"] if e["element_type"] == "table")
    assert table["rows_preview"][1][1] == "1.23"
    assert table["rows_preview"][2][2] == "2.72"
    caps = [e for e in p["structure"]["elements"] if e["element_type"] == "table_caption"]
    assert caps and "表1" in caps[0]["text"]


def test_api_docx_convert(auth):
    f = upload(auth, SAMPLES / "thesis_messy.docx")
    parsed = ok(auth.post("/api/v1/tables/parse", json={"file_id": f["id"]}))
    assert parsed["source_type"] == "docx"
    assert len(parsed["tables"]) == 1
    created = ok(auth.post("/api/v1/tables/three-line", json={"file_id": f["id"], "table_index": 0, "config": {"size_pt": 10.5, "caption": "表1 误差对比"}}))
    job = run_jobs_until(created["job"]["id"])
    assert job["status"] == "SUCCEEDED", job["error_message"]
    out_id = job["result_data"]["output_file_id"]
    r = auth.get(f"/api/v1/files/{out_id}/download")
    assert r.status_code == 200
    b = _borders(r.content)
    assert b["top"][0] == "single"
    exp = ok(auth.post("/api/v1/tables/export", json={"output_file_id": out_id}))
    assert exp["download_url"]


def test_api_excel_convert(auth):
    f = upload(auth, SAMPLES / "experiment_data.xlsx")
    parsed = ok(auth.post("/api/v1/tables/parse", json={"file_id": f["id"], "sheet": "分组实验"}))
    assert parsed["source_type"] == "xlsx"
    assert parsed["tables"][0]["row_count"] == 121
    created = ok(auth.post("/api/v1/tables/three-line", json={"file_id": f["id"], "sheet": "分组实验", "config": {}}))
    job = run_jobs_until(created["job"]["id"])
    assert job["status"] == "SUCCEEDED", job["error_message"]
    r = auth.get(f"/api/v1/files/{job['result_data']['output_file_id']}/download")
    p = parse_document(r.content)
    table = next(e for e in p["structure"]["elements"] if e["element_type"] == "table")
    assert table["row_count"] == 121


def test_api_excel_parse_with_missing_values(auth):
    f = upload(auth, SAMPLES / "experiment_data.xlsx")
    parsed = ok(auth.post("/api/v1/tables/parse", json={"file_id": f["id"]}))
    assert parsed["source_type"] == "xlsx"
    rows = parsed["tables"][0]["rows_preview"]
    assert all(isinstance(cell, str) for row in rows for cell in row)
    assert any(cell == "" for row in rows for cell in row)  # NaN must serialize as empty cell


def test_invalid_table_index(auth):
    f = upload(auth, SAMPLES / "thesis_messy.docx")
    created = ok(auth.post("/api/v1/tables/three-line", json={"file_id": f["id"], "table_index": 99}))
    job = run_jobs_until(created["job"]["id"])
    assert job["status"] == "FAILED"
    assert "超出范围" in job["error_message"]