"""Reverse-parse a template DOCX into a RuleSet with confidence report."""
import re

from app.engines.document.parser import parse_document
from app.engines.document.rules import RuleSet


def _clean_font(d: dict) -> dict:
    return {k: v for k, v in d.items() if v is not None}


def _clean_para(d: dict) -> dict:
    out = {}
    for k, v in d.items():
        if v is None:
            continue
        if k == "alignment" and v == "left":
            continue
        if k == "line_spacing_multiple" and v == 1.0:
            continue
        out[k] = v
    return out


def parse_template(data: bytes, name: str = "上传模板") -> dict:
    parsed = parse_document(data)
    structure = parsed["structure"]
    elements = structure["elements"]
    report: dict[str, dict] = {}
    styles: dict[str, dict] = {}

    def record(target: str, eff: dict, status: str, source: str):
        styles[target] = {"font": _clean_font(eff["font"]), "paragraph": _clean_para(eff["paragraph"])}
        report[target] = {"status": status, "source": source}

    # page settings: explicit from sectPr
    page = structure["page"]
    page_rule = {"size": page["size"] if page["size"] in ("A4", "A3", "Letter") else "A4",
                 "orientation": page["orientation"] or "portrait"}
    for k in ("margin_top_mm", "margin_bottom_mm", "margin_left_mm", "margin_right_mm"):
        if page[k] is not None:
            page_rule[k] = page[k]
    report["page"] = {"status": "explicit" if page["size"] else "inferred", "source": "sectPr 页面设置"}

    # headings: prefer highest-confidence samples per level
    for level in (1, 2, 3):
        target = f"heading_{level}"
        candidates = [e for e in elements if e.get("element_type") == target]
        candidates.sort(key=lambda e: {"high": 0, "medium": 1, "low": 2}.get(e.get("recognition_confidence"), 3))
        if candidates:
            best = candidates[0]
            status = "explicit" if best["recognition_confidence"] == "high" else "inferred"
            record(target, best["effective_style"], status, f"模板段落「{best['text'][:30]}」（{best['recognition_basis']}）")
        else:
            report[target] = {"status": "missing", "source": "模板中未找到该级标题样例"}

    titles = [e for e in elements if e.get("element_type") == "title"]
    if titles:
        record("title", titles[0]["effective_style"], "explicit" if titles[0]["recognition_confidence"] == "high" else "inferred", f"模板主标题「{titles[0]['text'][:30]}」")
    else:
        report["title"] = {"status": "missing", "source": "模板中未识别到主标题"}

    bodies = [e for e in elements if e.get("element_type") == "body" and len(e.get("text", "")) > 20]
    if bodies:
        record("body", bodies[0]["effective_style"], "explicit", f"正文段落样例（{len(bodies)} 段）")
    else:
        report["body"] = {"status": "missing", "source": "模板中未找到正文样例"}

    fig_caps = [e for e in elements if e.get("element_type") == "figure_caption"]
    if fig_caps:
        record("figure_caption", fig_caps[0]["effective_style"], "explicit", "图注样例")
    else:
        report["figure_caption"] = {"status": "missing", "source": "模板中未找到图注样例"}

    tab_caps = [e for e in elements if e.get("element_type") == "table_caption"]
    if tab_caps:
        record("table_caption", tab_caps[0]["effective_style"], "explicit", "表注样例")
    else:
        report["table_caption"] = {"status": "missing", "source": "模板中未找到表注样例"}

    refs = [e for e in elements if e.get("element_type") == "references"]
    if refs:
        record("references", refs[0]["effective_style"], "explicit", "参考文献条目样例")
    else:
        report["references"] = {"status": "missing", "source": "模板中未找到参考文献样例"}

    # table cell style from first table first cell paragraph
    tables = [e for e in elements if e.get("element_type") == "table"]
    if tables:
        report["table"] = {"status": "inferred", "source": f"检测到 {len(tables)} 个表格，三线表参数需人工确认"}
    else:
        report["table"] = {"status": "missing", "source": "模板中未找到表格"}

    ruleset = RuleSet(name=name, page=page_rule, styles=styles)
    return {
        "rule_config": ruleset.model_dump(exclude_none=True),
        "confidence_report": report,
        "stats": structure["stats"],
    }