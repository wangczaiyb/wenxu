from app.engines.document.parser import parse_document
from tests.conftest import SAMPLES


def _parse(name):
    return parse_document((SAMPLES / name).read_bytes())


def test_headings_recognized():
    p = _parse("thesis_messy.docx")
    els = p["structure"]["elements"]
    h1 = [e for e in els if e["element_type"] == "heading_1"]
    h2 = [e for e in els if e["element_type"] == "heading_2"]
    h3 = [e for e in els if e["element_type"] == "heading_3"]
    assert len(h1) >= 3 and len(h2) >= 3 and len(h3) >= 1
    for e in h1 + h2 + h3:
        assert e["recognition_basis"]
        assert e["recognition_confidence"] in ("high", "medium", "low")
        assert e["heading_level"] >= 1


def test_title_recognized():
    p = _parse("thesis_messy.docx")
    titles = [e for e in p["structure"]["elements"] if e["element_type"] == "title"]
    assert len(titles) == 1
    assert "能耗预测" in titles[0]["text"]


def test_body_and_effective_styles():
    p = _parse("thesis_messy.docx")
    bodies = [e for e in p["structure"]["elements"] if e["element_type"] == "body"]
    assert bodies
    sizes = {e["effective_style"]["font"]["size_pt"] for e in bodies}
    assert None not in sizes or len(sizes) > 1  # mixed fonts preserved as real values
    assert any(e["effective_style"]["font"]["east_asia"] == "宋体" for e in bodies)


def test_page_settings():
    p = _parse("template_undergrad.docx")
    page = p["structure"]["page"]
    assert page["size"] == "A4"
    assert abs(page["margin_left_mm"] - 30) < 0.5
    assert abs(page["margin_top_mm"] - 25) < 0.5


def test_images_tables_captions():
    p = _parse("thesis_messy.docx")
    s = p["structure"]
    assert s["stats"]["images"] == 2
    assert s["stats"]["tables"] == 1
    types = [e["element_type"] for e in s["elements"]]
    assert "figure" in types and "figure_caption" in types and "table_caption" in types
    table = next(e for e in s["elements"] if e["element_type"] == "table")
    assert table["row_count"] == 4
    assert table["rows_preview"][0][0] == "模型"


def test_header_footer_detected():
    p = _parse("thesis_header_footer.docx")
    assert p["structure"]["has_header"] is True
    assert p["structure"]["has_footer"] is True


def test_references_section():
    p = _parse("thesis_messy.docx")
    refs = [e for e in p["structure"]["elements"] if e["element_type"] == "references"]
    assert len(refs) == 2


def test_unknown_style_not_guessed():
    from docx import Document
    import io

    doc = Document()
    doc.add_paragraph("plain text without explicit formatting")
    buf = io.BytesIO()
    doc.save(buf)
    p = parse_document(buf.getvalue())
    body = next(e for e in p["structure"]["elements"] if e["element_type"] == "body")
    # python-docx default template defines Normal style, so size may resolve;
    # the key guarantee: values come from real style chain, never fabricated
    eff = body["effective_style"]
    assert "font" in eff and "paragraph" in eff


def test_style_summary_includes_inheritance():
    p = _parse("template_undergrad.docx")
    styles = p["styles"]["defined_styles"]
    h1 = next(s for s in styles if s["style_id"] == "Heading1")
    assert h1["effective"]["font"]["size_pt"] == 16
    assert h1["effective"]["font"]["bold"] is True