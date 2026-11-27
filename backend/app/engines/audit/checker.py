"""Deterministic document quality checks + per-issue confirmed fixes."""
import re
import uuid

from app.engines.document.parser import parse_document

CJK_RE = re.compile(r"[\u4e00-\u9fff]")
EN_PUNC_MAP = {",": "，", ";": "；", ":": "：", "?": "？", "!": "！"}
FIG_NUM_RE = re.compile(r"^(?:图|Figure|Fig\.?)\s*(\d+(?:[-–.．]\d+)*)", re.IGNORECASE)
TAB_NUM_RE = re.compile(r"^(?:表|Table)\s*(\d+(?:[-–.．]\d+)*)", re.IGNORECASE)
FIG_REF_RE = re.compile(r"(?:如|见|参见|详见)?图\s*(\d+(?:[-–.．]\d+)*)")
TAB_REF_RE = re.compile(r"(?:如|见|参见|详见)?表\s*(\d+(?:[-–.．]\d+)*)")
HEADING_NUM_RE = re.compile(r"^(\d+(?:\.\d+)*)")


def _issue(itype, severity, el, description, suggestion, can_fix=False, fix=None):
    return {
        "issue_id": f"iss_{uuid.uuid4().hex[:10]}",
        "issue_type": itype,
        "severity": severity,
        "element_id": el.get("element_id"),
        "paragraph_index": el.get("paragraph_index"),
        "original_text": (el.get("text") or "")[:200],
        "problem_description": description,
        "suggestion": suggestion,
        "can_auto_fix": can_fix,
        "fix_status": "pending",
        "fix": fix,
    }


def check_punctuation(elements) -> list[dict]:
    issues = []
    for el in elements:
        text = el.get("text") or ""
        if not text.strip() or el.get("element_type") in ("figure", "table", "empty"):
            continue
        if re.search(r"[\u4e00-\u9fff]  +|  +[\u4e00-\u9fff]|[\u4e00-\u9fff] {2,}[\u4e00-\u9fff]", text) or re.search(r"\S {2,}\S", text):
            fixed = re.sub(r" {2,}", " ", text)
            issues.append(_issue("extra_spaces", "low", el, "存在连续多余空格", "将连续空格压缩为单个空格", True, {"kind": "regex", "pattern": r" {2,}", "replacement": " ", "fixed_text": fixed}))
        # English punctuation surrounded by CJK
        bad = []
        for m in re.finditer(r"[\u4e00-\u9fff]([,;:?!])|([,;:?!])[\u4e00-\u9fff]", text):
            punc = m.group(1) or m.group(2)
            bad.append(punc)
        if bad:
            fixed = re.sub(r"(?<=[\u4e00-\u9fff])([,;:?!])", lambda m: EN_PUNC_MAP[m.group(1)], text)
            fixed = re.sub(r"([,;:?!])(?=[\u4e00-\u9fff])", lambda m: EN_PUNC_MAP[m.group(1)], fixed)
            issues.append(_issue("punctuation_mix", "low", el, f"中文语境使用英文标点: {' '.join(sorted(set(bad)))}", "替换为对应中文标点", True, {"kind": "replace_text", "fixed_text": fixed}))
        m = re.search(r"([。，；：、！？])\1+", text)
        if m:
            fixed = re.sub(r"([。，；：、！？])\1+", r"\1", text)
            issues.append(_issue("consecutive_punctuation", "low", el, f"连续重复标点「{m.group(0)}」", "保留一个标点", True, {"kind": "replace_text", "fixed_text": fixed}))
        if re.search(r"[\u4e00-\u9fff]\.(?![\d a-zA-Z])", text) and not re.search(r"\d\.\d", text):
            fixed = re.sub(r"(?<=[\u4e00-\u9fff])\.(?![\d a-zA-Z])", "。", text)
            issues.append(_issue("punctuation_mix", "low", el, "中文句尾使用英文句点", "替换为中文句号。", True, {"kind": "replace_text", "fixed_text": fixed}))
    return issues


def check_heading_numbers(elements) -> list[dict]:
    issues = []
    seq: dict[int, list] = {}
    prev_level = 0
    for el in elements:
        etype = el.get("element_type", "")
        if not etype.startswith("heading_"):
            continue
        level = int(etype[-1])
        if prev_level and level > prev_level + 1:
            issues.append(_issue("heading_level_skip", "medium", el, f"标题层级从 {prev_level} 级直接跳到 {level} 级", "补充中间层级标题或调整本标题层级"))
        prev_level = level
        m = HEADING_NUM_RE.match((el.get("text") or "").strip())
        if not m:
            continue
        parts = tuple(int(x) for x in m.group(1).split("."))
        seq.setdefault(len(parts), []).append((parts, el))
    for depth, items in seq.items():
        expected_prev = None
        for parts, el in items:
            if expected_prev is not None:
                expected = list(expected_prev)
                expected[-1] += 1
                if parts[:-1] != expected_prev[:-1]:
                    expected = list(parts[:-1]) + [1]
                if parts != tuple(expected):
                    issues.append(_issue("heading_number_gap", "medium", el, f"标题编号 {'.'.join(map(str, parts))} 与前一编号 {'.'.join(map(str, expected_prev))} 不连续", f"建议编号 {'.'.join(map(str, expected))}"))
            expected_prev = parts
    return issues


def _norm_num(s: str) -> str:
    return s.replace("–", "-").replace("．", ".").replace("。", ".")


def check_figure_table_numbers(elements) -> list[dict]:
    issues = []
    fig_defs, tab_defs = {}, {}
    fig_refs, tab_refs = set(), set()
    body_texts = []
    for el in elements:
        etype = el.get("element_type", "")
        text = (el.get("text") or "").strip()
        if etype == "figure_caption":
            m = FIG_NUM_RE.match(text)
            if m:
                fig_defs[_norm_num(m.group(1))] = el
        elif etype == "table_caption":
            m = TAB_NUM_RE.match(text)
            if m:
                tab_defs[_norm_num(m.group(1))] = el
        elif etype in ("body", "references"):
            body_texts.append(text)
            for m in FIG_REF_RE.finditer(text):
                fig_refs.add(_norm_num(m.group(1)))
            for m in TAB_REF_RE.finditer(text):
                tab_refs.add(_norm_num(m.group(1)))
    for name, defs, refs, label in (("figure", fig_defs, fig_refs, "图"), ("table", tab_defs, tab_refs, "表")):
        nums = sorted(defs.keys(), key=lambda s: [int(x) for x in s.split("-")[0].split(".")])
        prev = None
        for num in nums:
            main = num.split("-")[0].split(".")
            if prev is not None:
                prev_main = prev.split("-")[0].split(".")
                if main[:-1] == prev_main[:-1]:
                    try:
                        if int(main[-1]) != int(prev_main[-1]) + 1:
                            issues.append(_issue(f"{name}_number_gap", "medium", defs[num], f"{label}编号 {num} 与前一编号 {prev} 不连续", f"建议调整为 {label}{'.'.join(prev_main[:-1] + [str(int(prev_main[-1]) + 1)])}"))
                    except ValueError:
                        pass
            prev = num
        for num, el in defs.items():
            if num not in refs:
                issues.append(_issue(f"{name}_missing_citation", "medium", el, f"{label}{num} 在正文中未被引用", f"在正文相关位置补充「如{label}{num}所示」等引用"))
        for num in sorted(refs - set(defs.keys())):
            issues.append(_issue(f"{name}_dangling_reference", "medium", {"element_id": None, "paragraph_index": None, "text": ""}, f"正文引用了{label}{num}，但未找到对应{label}注", f"补充{label}{num}或删除该引用"))
    # missing captions near figures/tables
    for i, el in enumerate(elements):
        if el.get("element_type") == "figure":
            nxt = elements[i + 1] if i + 1 < len(elements) else None
            if not nxt or nxt.get("element_type") != "figure_caption":
                issues.append(_issue("figure_missing_caption", "medium", el, "图片下方缺少图注", "为图片补充「图N 图题」格式的图注"))
        if el.get("element_type") == "table":
            prev = elements[i - 1] if i > 0 else None
            if not prev or prev.get("element_type") != "table_caption":
                issues.append(_issue("table_missing_caption", "medium", el, "表格上方缺少表注", "为表格补充「表N 表题」格式的表注"))
    return issues


def check_format(elements, structure) -> list[dict]:
    issues = []
    sizes = {}
    for el in elements:
        if el.get("element_type") == "body":
            size = (el.get("effective_style") or {}).get("font", {}).get("size_pt")
            if size:
                sizes.setdefault(size, 0)
                sizes[size] += 1
    if len(sizes) > 1:
        dominant = max(sizes, key=sizes.get)
        for el in elements:
            if el.get("element_type") == "body":
                size = (el.get("effective_style") or {}).get("font", {}).get("size_pt")
                if size and size != dominant:
                    issues.append(_issue("body_font_inconsistent", "high", el, f"正文字号 {size}pt 与全文主字号 {dominant}pt 不一致", f"统一为 {dominant}pt 或使用格式工程批量规范化"))
    for el in elements:
        if str(el.get("element_type", "")).startswith("heading") and el.get("recognition_confidence") == "low":
            issues.append(_issue("heading_low_confidence", "medium", el, f"标题「{(el.get('text') or '')[:30]}」仅凭格式特征推断（{el.get('recognition_basis')}）", "建议在文档工作台中人工确认该段落类型"))
    if not structure.get("stats", {}).get("headings"):
        issues.append(_issue("no_headings", "high", {"element_id": None, "paragraph_index": None, "text": ""}, "未识别到任何标题结构", "检查文档是否使用了标题样式或规范编号"))
    return issues


def run_checks(data: bytes) -> dict:
    parsed = parse_document(data)
    elements = parsed["structure"]["elements"]
    issues = []
    issues += check_punctuation(elements)
    issues += check_heading_numbers(elements)
    issues += check_figure_table_numbers(elements)
    issues += check_format(elements, parsed["structure"])
    return {
        "issues": issues,
        "issue_count": len(issues),
        "checked_items": 4,
        "high_count": sum(1 for i in issues if i["severity"] == "high"),
        "medium_count": sum(1 for i in issues if i["severity"] == "medium"),
        "low_count": sum(1 for i in issues if i["severity"] == "low"),
        "auto_fixable": sum(1 for i in issues if i["can_auto_fix"]),
        "stats": parsed["structure"]["stats"],
    }


def apply_issue_fix(data: bytes, issue: dict) -> bytes:
    """Apply one confirmed text fix to a copy of the DOCX, preserving structure."""
    import io
    import zipfile

    from lxml import etree

    from app.engines.document.ooxml import paragraph_text, qn, rebuild_docx

    fix = issue.get("fix")
    if not fix or not issue.get("can_auto_fix"):
        raise ValueError("该问题不支持自动修复")
    element_id = issue.get("element_id")
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        doc_root = etree.fromstring(zf.read("word/document.xml"))
    body = doc_root.find(qn("w:body"))
    target = None
    for idx, child in enumerate(body):
        if f"p{idx}" == element_id and child.tag == qn("w:p"):
            target = child
            break
    if target is None:
        raise ValueError("问题对应段落不存在（文档可能已被修改，请重新检查）")
    old_text = paragraph_text(target)
    if fix["kind"] == "regex":
        new_text = re.sub(fix["pattern"], fix["replacement"], old_text)
    else:
        new_text = fix["fixed_text"]
    if new_text == old_text:
        raise ValueError("段落文本已变化，无需修复或请重新检查")
    # per-run replacement keeps run formatting; fall back to whole-paragraph rewrite
    changed = False
    for t in target.iter(qn("w:t")):
        if not t.text:
            continue
        if fix["kind"] == "regex":
            replaced = re.sub(fix["pattern"], fix["replacement"], t.text)
        else:
            replaced = t.text
            for a, b in EN_PUNC_MAP.items():
                replaced = re.sub(rf"(?<=[\u4e00-\u9fff]){re.escape(a)}", b, replaced)
                replaced = re.sub(rf"{re.escape(a)}(?=[\u4e00-\u9fff])", b, replaced)
            replaced = re.sub(r"(?<=[\u4e00-\u9fff])\.(?![\d a-zA-Z])", "。", replaced)
            replaced = re.sub(r"([。，；：、！？])\1+", r"\1", replaced)
        if replaced != t.text:
            t.text = replaced
            changed = True
    if not changed or paragraph_text(target) != new_text:
        ts = list(target.iter(qn("w:t")))
        if not ts:
            raise ValueError("段落不含可修改文本")
        ts[0].text = new_text
        for t in ts[1:]:
            t.text = ""
    return rebuild_docx(data, {"word/document.xml": doc_root})


def run_audit_job(db, job) -> dict:
    from app.infrastructure.storage import local as storage
    from app.models import AuditReport, File

    data_in = job.input_data or {}
    file = db.get(File, data_in.get("file_id"))
    if not file:
        raise ValueError("文件不存在")
    data = storage.read_bytes(file.storage_key)
    result = run_checks(data)
    report = AuditReport(file_id=file.id, owner_id=job.user_id, audit_type=data_in.get("audit_type", "full"), issue_details=result["issues"], issue_count=result["issue_count"])
    db.add(report)
    db.commit()
    return {"report_id": report.id, "file_id": file.id, **{k: v for k, v in result.items() if k != "issues"}, "issue_count": result["issue_count"]}