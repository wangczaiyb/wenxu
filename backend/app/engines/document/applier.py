"""Precise format application: modify only target OOXML nodes, preserve everything else."""
import io
import zipfile

from lxml import etree

from app.engines.document.diff import compute_diff
from app.engines.document.ooxml import (
    PAGE_SIZES_MM, apply_font_to_rpr, apply_paragraph_to_ppr, get_or_create,
    has_complex_objects, has_drawing, mm_to_twips, paragraph_text, qn, rebuild_docx,
)
from app.engines.document.parser import parse_document
from app.engines.document.rules import RuleSet, SCOPE_TARGETS


def _apply_page(doc_root, page_rule):
    sect = doc_root.find(f".//{qn('w:sectPr')}")
    if sect is None:
        return False
    width_mm, height_mm = PAGE_SIZES_MM[page_rule.size]
    if page_rule.orientation == "landscape":
        width_mm, height_mm = height_mm, width_mm
    pgsz = get_or_create(sect, "w:pgSz")
    pgsz.set(qn("w:w"), str(mm_to_twips(width_mm)))
    pgsz.set(qn("w:h"), str(mm_to_twips(height_mm)))
    if page_rule.orientation == "landscape":
        pgsz.set(qn("w:orient"), "landscape")
    elif qn("w:orient") in pgsz.attrib:
        del pgsz.attrib[qn("w:orient")]
    pgmar = get_or_create(sect, "w:pgMar")
    for key, attr in (("margin_top_mm", "w:top"), ("margin_bottom_mm", "w:bottom"), ("margin_left_mm", "w:left"), ("margin_right_mm", "w:right")):
        v = getattr(page_rule, key)
        if v is not None:
            pgmar.set(qn(attr), str(mm_to_twips(v)))
    return True


def _apply_to_paragraph(p, rule, report: dict, element_id: str):
    if has_complex_objects(p):
        report["skipped"].append({"element_id": element_id, "reason": "包含公式/域/复杂对象，为保证安全跳过"})
        return
    font = rule.font.model_dump(exclude_none=True)
    para = rule.paragraph.model_dump(exclude_none=True)
    if para:
        ppr = get_or_create(p, "w:pPr", 0)
        apply_paragraph_to_ppr(ppr, para)
    if font:
        for run in p.findall(qn("w:r")):
            if has_drawing(run):
                continue
            rpr = run.find(qn("w:rPr"))
            if rpr is None:
                rpr = etree.SubElement(run, qn("w:rPr"))
                run.insert(0, rpr)
            apply_font_to_rpr(rpr, font)
    report["modified"] += 1


def apply_format(data: bytes, ruleset: RuleSet, scope: str = "all") -> tuple[bytes, dict]:
    if scope not in SCOPE_TARGETS:
        raise ValueError(f"未知应用范围: {scope}")
    parsed = parse_document(data)
    structure = parsed["structure"]
    targets = SCOPE_TARGETS[scope]

    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        doc_root = etree.fromstring(zf.read("word/document.xml"))
    body = doc_root.find(qn("w:body"))
    children = list(body)

    report = {"modified": 0, "skipped": [], "scope": scope}
    by_index = {e["body_index"]: e for e in structure["elements"] if "body_index" in e}

    for idx, child in enumerate(children):
        el = by_index.get(idx)
        if not el:
            continue
        etype = el.get("element_type")
        if etype not in targets or etype not in ruleset.styles:
            continue
        rule = ruleset.styles[etype]
        if child.tag == qn("w:tbl"):
            for p in child.iter(qn("w:p")):
                _apply_to_paragraph(p, rule, report, el["element_id"])
        elif child.tag == qn("w:p"):
            _apply_to_paragraph(child, rule, report, el["element_id"])

    if scope == "all" and ruleset.page:
        if _apply_page(doc_root, ruleset.page):
            report["page_modified"] = True

    new_data = rebuild_docx(data, {"word/document.xml": doc_root})

    # verification: zip integrity + structure/text/media preservation
    with zipfile.ZipFile(io.BytesIO(new_data)) as zf:
        bad = zf.testzip()
        if bad is not None:
            raise RuntimeError(f"输出文件 ZIP 校验失败: {bad}")
        new_names = set(zf.namelist())
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        old_names = set(zf.namelist())
    if new_names != old_names:
        raise RuntimeError("输出文件包结构与原文件不一致")

    reparsed = parse_document(new_data)
    new_structure = reparsed["structure"]
    old_texts = [e.get("text", "") for e in structure["elements"]]
    new_texts = [e.get("text", "") for e in new_structure["elements"]]
    verification = {
        "zip_ok": True,
        "parts_preserved": True,
        "element_count_before": len(old_texts),
        "element_count_after": len(new_texts),
        "text_preserved": old_texts == new_texts,
        "images_before": structure["stats"]["images"],
        "images_after": new_structure["stats"]["images"],
        "tables_before": structure["stats"]["tables"],
        "tables_after": new_structure["stats"]["tables"],
        "media_preserved": structure["media"] == new_structure["media"],
    }
    if not verification["text_preserved"]:
        raise RuntimeError("验证失败：处理后文本内容发生变化，已放弃输出")
    if verification["images_after"] < verification["images_before"] or verification["tables_after"] < verification["tables_before"]:
        raise RuntimeError("验证失败：图片或表格丢失，已放弃输出")

    remaining = compute_diff(new_structure, ruleset, scope)
    report["verification"] = verification
    report["remaining_diff_count"] = remaining["diff_count"]
    report["new_structure"] = new_structure
    return new_data, report


def apply_format_job(db, job) -> dict:
    from app.api.v1.files import register_file
    from app.infrastructure.storage import local as storage
    from app.models import DocumentVersion, File, User

    data_in = job.input_data or {}
    file = db.get(File, data_in.get("file_id"))
    if not file:
        raise ValueError("源文件不存在")
    user = db.get(User, job.user_id)
    ruleset = RuleSet.model_validate(data_in.get("ruleset") or {})
    scope = data_in.get("scope", "all")
    source_id = data_in.get("source_file_id") or file.id
    original = db.get(File, source_id) or file
    data = storage.read_bytes(original.storage_key)

    new_data, report = apply_format(data, ruleset, scope)
    stem = original.original_name.rsplit(".", 1)[0]
    out_name = f"{stem}_formatted_v{job.retry_count + 1}.docx"
    out_file = register_file(db, user, job.project_id, out_name, new_data, "processed", ".docx", source_file_id=original.id)

    version_number = db.query(DocumentVersion).filter(DocumentVersion.source_file_id == original.id).count() + 1
    version = DocumentVersion(
        project_id=job.project_id,
        source_file_id=original.id,
        output_file_id=out_file.id,
        version_number=version_number,
        operation_config={"ruleset": ruleset.model_dump(exclude_none=True), "scope": scope},
    )
    db.add(version)
    db.commit()
    report.pop("new_structure", None)
    return {
        "output_file_id": out_file.id,
        "output_name": out_name,
        "version_id": version.id,
        "version_number": version_number,
        "report": report,
    }