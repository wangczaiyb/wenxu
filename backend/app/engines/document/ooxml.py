"""Low-level OOXML helpers: namespaces, unit conversion, property读写.

Units: font size pt -> half-points (w:sz); spacing pt -> twips (1pt=20twip);
page mm -> twips (1mm≈56.6929twip); line multiple -> 240 * multiple.
"""
import copy
import io
import zipfile

from lxml import etree

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
NS = {"w": W_NS, "m": M_NS}


def w(tag: str) -> str:
    return f"{{{W_NS}}}{tag}"


def qn(tag: str) -> str:
    prefix, local = tag.split(":")
    return f"{{{NS[prefix]}}}{local}"


TWIPS_PER_PT = 20
TWIPS_PER_MM = 720 / 12.7  # 56.6929...

PAGE_SIZES_MM = {"A4": (210, 297), "A3": (297, 420), "Letter": (215.9, 279.4)}


def pt_to_twips(pt: float) -> int:
    return int(round(pt * TWIPS_PER_PT))


def mm_to_twips(mm: float) -> int:
    return int(round(mm * TWIPS_PER_MM))


def twips_to_pt(v) -> float | None:
    try:
        return round(int(v) / TWIPS_PER_PT, 2)
    except (TypeError, ValueError):
        return None


def twips_to_mm(v) -> float | None:
    try:
        return round(int(v) / TWIPS_PER_MM, 1)
    except (TypeError, ValueError):
        return None


def load_docx(data: bytes) -> dict[str, etree._Element]:
    """Parse the XML parts we care about; keep raw bytes of everything else."""
    trees: dict[str, etree._Element] = {}
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        for name in ("word/document.xml", "word/styles.xml", "word/numbering.xml", "word/settings.xml"):
            if name in zf.namelist():
                trees[name] = etree.fromstring(zf.read(name))
    return trees


def rebuild_docx(original: bytes, modified: dict[str, etree._Element]) -> bytes:
    """Copy the original package, replacing only the modified XML parts."""
    out = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(original)) as zin, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            if item.filename in modified:
                payload = etree.tostring(modified[item.filename], xml_declaration=True, encoding="UTF-8", standalone=True)
            else:
                payload = zin.read(item.filename)
            zout.writestr(item, payload)
    return out.getvalue()


def get_or_create(parent: etree._Element, tag: str, index: int = 0) -> etree._Element:
    el = parent.find(qn(tag))
    if el is None:
        el = etree.Element(qn(tag))
        parent.insert(index, el)
    return el


def set_attr(parent: etree._Element, child_tag: str, attr: str, value: str, index: int = 0):
    child = get_or_create(parent, child_tag, index)
    child.set(qn(attr), value)


def remove_child(parent: etree._Element, child_tag: str):
    child = parent.find(qn(child_tag))
    if child is not None:
        parent.remove(child)


def paragraph_text(p: etree._Element) -> str:
    return "".join(t.text or "" for t in p.iter(qn("w:t")))


def has_complex_objects(p: etree._Element) -> bool:
    for tag in ("w:object", "w:pict", "m:oMath", "m:oMathPara", "w:fldSimple"):
        if p.find(f".//{qn(tag)}") is not None:
            return True
    if p.find(f".//{qn('w:instrText')}") is not None:
        return True
    return False


def has_drawing(run: etree._Element) -> bool:
    return run.find(f".//{qn('w:drawing')}") is not None or run.find(f".//{qn('w:pict')}") is not None


def run_has_text(run: etree._Element) -> bool:
    return any((t.text or "").strip() for t in run.iter(qn("w:t")))


def apply_font_to_rpr(rpr: etree._Element, font: dict):
    if font.get("east_asia") or font.get("latin"):
        rfonts = get_or_create(rpr, "w:rFonts", 0)
        if font.get("latin"):
            rfonts.set(qn("w:ascii"), font["latin"])
            rfonts.set(qn("w:hAnsi"), font["latin"])
        if font.get("east_asia"):
            rfonts.set(qn("w:eastAsia"), font["east_asia"])
        if font.get("latin"):
            rfonts.set(qn("w:cs"), font["latin"])
    if font.get("size_pt") is not None:
        half = str(int(round(font["size_pt"] * 2)))
        set_attr(rpr, "w:sz", "w:val", half)
        set_attr(rpr, "w:szCs", "w:val", half)
    if font.get("bold") is not None:
        b = get_or_create(rpr, "w:b")
        b.set(qn("w:val"), "1" if font["bold"] else "0")
        bc = get_or_create(rpr, "w:bCs")
        bc.set(qn("w:val"), "1" if font["bold"] else "0")
    if font.get("italic") is not None:
        i = get_or_create(rpr, "w:i")
        i.set(qn("w:val"), "1" if font["italic"] else "0")
    if font.get("color"):
        set_attr(rpr, "w:color", "w:val", font["color"].lstrip("#").upper())
    if font.get("char_spacing_pt") is not None:
        set_attr(rpr, "w:spacing", "w:val", str(pt_to_twips(font["char_spacing_pt"])))


def apply_paragraph_to_ppr(ppr: etree._Element, para: dict):
    if para.get("alignment"):
        val = "both" if para["alignment"] == "justify" else para["alignment"]
        set_attr(ppr, "w:jc", "w:val", val)
    if para.get("line_spacing_multiple") is not None or para.get("line_spacing_pt") is not None:
        spacing = get_or_create(ppr, "w:spacing")
        if para.get("line_spacing_multiple") is not None:
            spacing.set(qn("w:line"), str(int(round(240 * para["line_spacing_multiple"]))))
            spacing.set(qn("w:lineRule"), "auto")
        else:
            spacing.set(qn("w:line"), str(pt_to_twips(para["line_spacing_pt"])))
            spacing.set(qn("w:lineRule"), "exact")
    if para.get("before_pt") is not None:
        spacing = get_or_create(ppr, "w:spacing")
        spacing.set(qn("w:before"), str(pt_to_twips(para["before_pt"])))
        spacing.set(qn("w:beforeLines"), "0")
    if para.get("after_pt") is not None:
        spacing = get_or_create(ppr, "w:spacing")
        spacing.set(qn("w:after"), str(pt_to_twips(para["after_pt"])))
        spacing.set(qn("w:afterLines"), "0")
    if para.get("first_line_indent_chars") is not None or para.get("first_line_indent_pt") is not None:
        ind = get_or_create(ppr, "w:ind")
        for attr in ("w:firstLine", "w:firstLineChars", "w:hanging", "w:hangingChars"):
            if qn(attr) in ind.attrib:
                del ind.attrib[qn(attr)]
        if para.get("first_line_indent_chars") is not None:
            ind.set(qn("w:firstLineChars"), str(int(round(para["first_line_indent_chars"] * 100))))
        else:
            ind.set(qn("w:firstLine"), str(pt_to_twips(para["first_line_indent_pt"])))
    if para.get("left_indent_pt") is not None:
        ind = get_or_create(ppr, "w:ind")
        ind.set(qn("w:left"), str(pt_to_twips(para["left_indent_pt"])))
        ind.set(qn("w:leftChars"), "0")
    if para.get("right_indent_pt") is not None:
        ind = get_or_create(ppr, "w:ind")
        ind.set(qn("w:right"), str(pt_to_twips(para["right_indent_pt"])))
        ind.set(qn("w:rightChars"), "0")


def clone(el: etree._Element) -> etree._Element:
    return copy.deepcopy(el)