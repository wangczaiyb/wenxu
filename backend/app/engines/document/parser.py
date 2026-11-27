"""DOCX structure recognition + effective style resolution.

Heading priority: outlineLvl > built-in heading style > style name > numbering
pattern > font features. Every recognition records basis + confidence.
Unresolvable style values stay None (unknown), never guessed.
"""
import io
import re
import zipfile

from lxml import etree

from app.engines.document.ooxml import (
    NS, has_complex_objects, paragraph_text, qn, run_has_text, twips_to_mm, twips_to_pt, w,
)

FIG_CAPTION_RE = re.compile(r"^(图|Figure|Fig\.?)\s*\d+([-–.．]\d+)*\s*[\.。:：]?\s*\S*", re.IGNORECASE)
TAB_CAPTION_RE = re.compile(r"^(表|Table)\s*\d+([-–.．]\d+)*\s*[\.。:：]?\s*\S*", re.IGNORECASE)
REF_HEADING_RE = re.compile(r"^(参考文献|references)\s*$", re.IGNORECASE)
H3_NUM_RE = re.compile(r"^\d+\.\d+\.\d+[\s\.、]")
H2_NUM_RE = re.compile(r"^\d+\.\d+[\s\.、]")
H1_NUM_RE = re.compile(r"^(\d+[\.、\s]|第[一二三四五六七八九十百\d]+[章部分篇])")
CN_H2_RE = re.compile(r"^[（(][一二三四五六七八九十\d]+[)）]")


def _val(el, attr="w:val"):
    if el is None:
        return None
    v = el.get(qn(attr))
    if v is None:
        return "on"  # <w:b/> means true
    return v


def _bool_val(el):
    v = _val(el)
    if v is None:
        return None
    return v not in ("0", "false", "off")


def extract_rpr_values(rpr) -> dict:
    out = {}
    if rpr is None:
        return out
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is not None:
        if rfonts.get(qn("w:eastAsia")):
            out["east_asia"] = rfonts.get(qn("w:eastAsia"))
        if rfonts.get(qn("w:ascii")):
            out["latin"] = rfonts.get(qn("w:ascii"))
    sz = rpr.find(qn("w:sz"))
    if sz is not None and sz.get(qn("w:val")):
        try:
            out["size_pt"] = int(sz.get(qn("w:val"))) / 2
        except ValueError:
            pass
    b = _bool_val(rpr.find(qn("w:b")))
    if b is not None:
        out["bold"] = b
    i = _bool_val(rpr.find(qn("w:i")))
    if i is not None:
        out["italic"] = i
    color = rpr.find(qn("w:color"))
    if color is not None and color.get(qn("w:val")) and color.get(qn("w:val")) != "auto":
        out["color"] = "#" + color.get(qn("w:val")).upper()
    spacing = rpr.find(qn("w:spacing"))
    if spacing is not None and spacing.get(qn("w:val")):
        out["char_spacing_pt"] = twips_to_pt(spacing.get(qn("w:val")))
    return out


def extract_ppr_values(ppr) -> dict:
    out = {}
    if ppr is None:
        return out
    jc = ppr.find(qn("w:jc"))
    if jc is not None and jc.get(qn("w:val")):
        v = jc.get(qn("w:val"))
        out["alignment"] = {"both": "justify", "distribute": "justify"}.get(v, v)
    spacing = ppr.find(qn("w:spacing"))
    if spacing is not None:
        line = spacing.get(qn("w:line"))
        rule = spacing.get(qn("w:lineRule"), "auto")
        if line:
            try:
                line_v = int(line)
                if rule == "auto":
                    out["line_spacing_multiple"] = round(line_v / 240, 3)
                    out.pop("line_spacing_pt", None)
                else:
                    out["line_spacing_pt"] = twips_to_pt(line)
                    out.pop("line_spacing_multiple", None)
            except ValueError:
                pass
        if spacing.get(qn("w:before")):
            out["before_pt"] = twips_to_pt(spacing.get(qn("w:before")))
        elif spacing.get(qn("w:beforeLines")):
            try:
                out["before_pt"] = round(int(spacing.get(qn("w:beforeLines"))) / 100 * 12, 2)
            except ValueError:
                pass
        if spacing.get(qn("w:after")):
            out["after_pt"] = twips_to_pt(spacing.get(qn("w:after")))
        elif spacing.get(qn("w:afterLines")):
            try:
                out["after_pt"] = round(int(spacing.get(qn("w:afterLines"))) / 100 * 12, 2)
            except ValueError:
                pass
    ind = ppr.find(qn("w:ind"))
    if ind is not None:
        if ind.get(qn("w:firstLineChars")):
            try:
                out["first_line_indent_chars"] = int(ind.get(qn("w:firstLineChars"))) / 100
                out.pop("first_line_indent_pt", None)
            except ValueError:
                pass
        elif ind.get(qn("w:firstLine")):
            out["first_line_indent_pt"] = twips_to_pt(ind.get(qn("w:firstLine")))
            out.pop("first_line_indent_chars", None)
        if ind.get(qn("w:left")):
            out["left_indent_pt"] = twips_to_pt(ind.get(qn("w:left")))
        if ind.get(qn("w:right")):
            out["right_indent_pt"] = twips_to_pt(ind.get(qn("w:right")))
    outline = ppr.find(qn("w:outlineLvl"))
    if outline is not None and outline.get(qn("w:val")):
        try:
            out["outline_level"] = int(outline.get(qn("w:val")))
        except ValueError:
            pass
    return out


class StyleResolver:
    def __init__(self, styles_root):
        self.styles: dict[str, dict] = {}
        self.default_font: dict = {}
        self.default_para: dict = {}
        self.default_style_id: str | None = None
        if styles_root is None:
            return
        dd = styles_root.find(qn("w:docDefaults"))
        if dd is not None:
            rprd = dd.find(qn("w:rPrDefault"))
            if rprd is not None:
                self.default_font = extract_rpr_values(rprd.find(qn("w:rPr")))
            pprd = dd.find(qn("w:pPrDefault"))
            if pprd is not None:
                self.default_para = extract_ppr_values(pprd.find(qn("w:pPr")))
        for s in styles_root.findall(qn("w:style")):
            sid = s.get(qn("w:styleId"))
            if not sid:
                continue
            name_el = s.find(qn("w:name"))
            based_el = s.find(qn("w:basedOn"))
            self.styles[sid] = {
                "style_id": sid,
                "name": name_el.get(qn("w:val")) if name_el is not None else sid,
                "type": s.get(qn("w:type"), "paragraph"),
                "based_on": based_el.get(qn("w:val")) if based_el is not None else None,
                "rpr": s.find(qn("w:rPr")),
                "ppr": s.find(qn("w:pPr")),
            }
            if s.get(qn("w:default")) == "1" and self.styles[sid]["type"] == "paragraph":
                self.default_style_id = sid

    def chain(self, style_id: str | None) -> list[dict]:
        chain = []
        seen = set()
        cur = style_id
        while cur and cur in self.styles and cur not in seen:
            seen.add(cur)
            chain.append(self.styles[cur])
            cur = self.styles[cur]["based_on"]
        return list(reversed(chain))

    def resolve(self, style_id: str | None, direct_ppr=None, direct_rpr=None) -> dict:
        font = dict(self.default_font)
        para = dict(self.default_para)
        for s in self.chain(style_id or self.default_style_id):
            font.update(extract_rpr_values(s["rpr"]))
            para.update(extract_ppr_values(s["ppr"]))
        para.update(extract_ppr_values(direct_ppr))
        font.update(extract_rpr_values(direct_rpr))
        # Word semantics defaults for boolean/enum properties
        font.setdefault("bold", False)
        font.setdefault("italic", False)
        para.setdefault("alignment", "left")
        if "line_spacing_multiple" not in para and "line_spacing_pt" not in para:
            para["line_spacing_multiple"] = 1.0
        for key in ("east_asia", "latin", "size_pt", "color", "char_spacing_pt"):
            font.setdefault(key, None)
        for key in ("before_pt", "after_pt", "first_line_indent_chars", "first_line_indent_pt", "left_indent_pt", "right_indent_pt"):
            para.setdefault(key, None)
        para.pop("outline_level", None)
        return {"font": font, "paragraph": para}

    def style_summary(self) -> list[dict]:
        out = []
        for sid, s in self.styles.items():
            if s["type"] != "paragraph":
                continue
            eff = self.resolve(sid)
            out.append({"style_id": sid, "name": s["name"], "based_on": s["based_on"], "effective": eff})
        return out


def _first_text_run_rpr(p):
    for run in p.findall(qn("w:r")):
        if run_has_text(run):
            return run.find(qn("w:rPr"))
    return None


def _style_id_of(p) -> str | None:
    ppr = p.find(qn("w:pPr"))
    if ppr is None:
        return None
    ps = ppr.find(qn("w:pStyle"))
    return ps.get(qn("w:val")) if ps is not None else None


def recognize_heading(text: str, style_id: str | None, resolver: StyleResolver, ppr, eff: dict) -> tuple[int | None, str, str]:
    """Returns (level, basis, confidence)."""
    stripped = text.strip()
    if not stripped:
        return None, "", ""
    direct_outline = extract_ppr_values(ppr).get("outline_level")
    if direct_outline is not None and 0 <= direct_outline <= 8:
        return direct_outline + 1, "outlineLvl", "high"
    chain = resolver.chain(style_id)
    for s in chain:
        sp = extract_ppr_values(s["ppr"])
        if sp.get("outline_level") is not None and 0 <= sp["outline_level"] <= 8:
            return sp["outline_level"] + 1, f"样式 {s['name']} 的 outlineLvl", "high"
    for s in chain:
        m = re.fullmatch(r"(?:heading|标题)\s*(\d)", s["name"], re.IGNORECASE)
        if m:
            return int(m.group(1)), f"内置标题样式 {s['name']}", "high"
        m = re.fullmatch(r"Heading(\d)", s["style_id"], re.IGNORECASE)
        if m:
            return int(m.group(1)), f"样式ID {s['style_id']}", "high"
    for s in chain:
        if re.search(r"标题|heading", s["name"], re.IGNORECASE):
            return 1, f"样式名称匹配 {s['name']}", "medium"
    if len(stripped) <= 80 and not stripped.endswith(("。", "；", "，", ".", ";", ",")):
        if H3_NUM_RE.match(stripped):
            return 3, "编号模式 x.x.x", "medium"
        if H2_NUM_RE.match(stripped):
            return 2, "编号模式 x.x", "medium"
        if H1_NUM_RE.match(stripped):
            return 1, "编号模式 章/1.", "medium"
        if CN_H2_RE.match(stripped) and eff["font"].get("bold"):
            return 2, "中文编号（一）+粗体", "low"
    size = eff["font"].get("size_pt")
    if eff["font"].get("bold") and size and size >= 14 and len(stripped) <= 40 and eff["paragraph"].get("alignment") in ("center", "left"):
        return 1, "格式特征推断（粗体+大字号+短文本）", "low"
    return None, "", ""


def parse_page_settings(doc_root) -> dict:
    sect = doc_root.find(f".//{qn('w:sectPr')}")
    page = {"size": None, "orientation": None, "margin_top_mm": None, "margin_bottom_mm": None, "margin_left_mm": None, "margin_right_mm": None}
    if sect is None:
        return page
    pgsz = sect.find(qn("w:pgSz"))
    if pgsz is not None:
        wv = pgsz.get(qn("w:w"))
        hv = pgsz.get(qn("w:h"))
        if wv and hv:
            wmm, hmm = twips_to_mm(wv), twips_to_mm(hv)
            page["orientation"] = "landscape" if wmm > hmm else "portrait"
            for name, (pw, ph) in {"A4": (210, 297), "A3": (297, 420), "Letter": (215.9, 279.4)}.items():
                if abs(min(wmm, hmm) - pw) < 3 and abs(max(wmm, hmm) - ph) < 3:
                    page["size"] = name
                    break
            else:
                page["size"] = f"{wmm}x{hmm}mm"
    pgmar = sect.find(qn("w:pgMar"))
    if pgmar is not None:
        for key, attr in (("margin_top_mm", "w:top"), ("margin_bottom_mm", "w:bottom"), ("margin_left_mm", "w:left"), ("margin_right_mm", "w:right")):
            v = pgmar.get(qn(attr))
            if v:
                page[key] = twips_to_mm(v)
    return page


def parse_table(tbl, table_index: int, body_index: int) -> dict:
    rows = []
    for tr in tbl.findall(qn("w:tr"))[:60]:
        cells = []
        for tc in tr.findall(qn("w:tc")):
            cells.append(" ".join(paragraph_text(p) for p in tc.findall(qn("w:p"))).strip())
        rows.append(cells)
    total_rows = len(tbl.findall(qn("w:tr")))
    return {
        "element_id": f"t{body_index}",
        "element_type": "table",
        "table_index": table_index,
        "body_index": body_index,
        "row_count": total_rows,
        "col_count": max((len(r) for r in rows), default=0),
        "rows_preview": rows,
        "text": f"表格 {table_index + 1}（{total_rows} 行）",
    }


def parse_document(data: bytes) -> dict:
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        names = zf.namelist()
        doc_root = etree.fromstring(zf.read("word/document.xml"))
        styles_root = etree.fromstring(zf.read("word/styles.xml")) if "word/styles.xml" in names else None
        media = [n for n in names if n.startswith("word/media/")]
        has_header = any(re.match(r"word/header\d*\.xml", n) for n in names)
        has_footer = any(re.match(r"word/footer\d*\.xml", n) for n in names)

    resolver = StyleResolver(styles_root)
    body = doc_root.find(qn("w:body"))
    elements = []
    warnings = []
    paragraph_index = 0
    table_index = 0
    image_count = 0
    in_references = False
    first_content_seen = False

    for body_index, child in enumerate(body):
        if child.tag == qn("w:tbl"):
            elements.append(parse_table(child, table_index, body_index))
            table_index += 1
            continue
        if child.tag != qn("w:p"):
            continue
        text = paragraph_text(child)
        ppr = child.find(qn("w:pPr"))
        style_id = _style_id_of(child)
        eff = resolver.resolve(style_id, ppr, _first_text_run_rpr(child))
        complex_obj = has_complex_objects(child)
        drawings = child.findall(f".//{qn('w:drawing')}") + child.findall(f".//{qn('w:pict')}")

        element = {
            "element_id": f"p{body_index}",
            "body_index": body_index,
            "paragraph_index": paragraph_index,
            "text": text,
            "style_id": style_id,
            "effective_style": eff,
            "has_complex_objects": complex_obj,
            "image_count": len(drawings),
        }
        paragraph_index += 1

        if not text.strip() and not drawings:
            element["element_type"] = "empty"
            elements.append(element)
            continue

        if drawings:
            image_count += len(drawings)
            element["element_type"] = "figure"
            element["recognition_basis"] = "包含图片对象"
            element["recognition_confidence"] = "high"
            elements.append(element)
            first_content_seen = True
            continue

        if FIG_CAPTION_RE.match(text.strip()) and len(text.strip()) < 120:
            element["element_type"] = "figure_caption"
            element["recognition_basis"] = "图注编号模式"
            element["recognition_confidence"] = "high"
            elements.append(element)
            continue
        if TAB_CAPTION_RE.match(text.strip()) and len(text.strip()) < 120:
            element["element_type"] = "table_caption"
            element["recognition_basis"] = "表注编号模式"
            element["recognition_confidence"] = "high"
            elements.append(element)
            continue

        if not first_content_seen:
            is_title_style = any(re.search(r"^title$|^标题$", s["name"], re.IGNORECASE) for s in resolver.chain(style_id))
            centered = eff["paragraph"].get("alignment") == "center"
            big = (eff["font"].get("size_pt") or 0) >= 15
            if is_title_style or (centered and big) or (centered and eff["font"].get("bold")):
                element["element_type"] = "title"
                element["recognition_basis"] = "标题样式" if is_title_style else "居中+大字号/粗体推断"
                element["recognition_confidence"] = "high" if is_title_style else "medium"
                elements.append(element)
                first_content_seen = True
                continue

        level, basis, confidence = recognize_heading(text, style_id, resolver, ppr, eff)
        if level is not None:
            if REF_HEADING_RE.match(text.strip()):
                in_references = True
            elif level <= 1 and in_references:
                in_references = False
            element["element_type"] = f"heading_{min(level, 3)}"
            element["heading_level"] = level
            element["recognition_basis"] = basis
            element["recognition_confidence"] = confidence
            elements.append(element)
            first_content_seen = True
            continue

        if in_references:
            element["element_type"] = "references"
            element["recognition_basis"] = "位于参考文献章节"
            element["recognition_confidence"] = "high"
            elements.append(element)
            continue

        element["element_type"] = "body"
        element["recognition_basis"] = "默认正文"
        element["recognition_confidence"] = "medium"
        elements.append(element)
        first_content_seen = True

    if any(e.get("has_complex_objects") for e in elements):
        warnings.append("文档包含公式/域/复杂对象，格式处理时将跳过这些段落以保证安全")

    structure = {
        "elements": elements,
        "page": parse_page_settings(doc_root),
        "media": media,
        "has_header": has_header,
        "has_footer": has_footer,
        "stats": {
            "paragraphs": paragraph_index,
            "tables": table_index,
            "images": image_count,
            "headings": sum(1 for e in elements if str(e.get("element_type", "")).startswith("heading")),
        },
        "warnings": warnings,
        "preview_note": "结构化预览：按文档顺序呈现段落/表格/图片，不模拟 Word 精确分页",
    }
    styles = {"defined_styles": resolver.style_summary(), "doc_defaults": {"font": resolver.default_font, "paragraph": resolver.default_para}}
    return {"structure": structure, "styles": styles}