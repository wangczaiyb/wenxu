"""Three-line table engine: DOCX in-place conversion & Excel -> DOCX."""
import io
import re
import zipfile

from lxml import etree
from pydantic import BaseModel, Field

from app.core.errors import ValidationError
from app.engines.document.ooxml import (
    apply_font_to_rpr, get_or_create, has_drawing, pt_to_twips, qn, rebuild_docx, set_attr,
)

FLOAT_RE = re.compile(r"^-?\d+(\.\d+)?$")


class ThreeLineConfig(BaseModel):
    top_border_pt: float = Field(default=1.5, ge=0.25, le=6)
    header_border_pt: float = Field(default=0.75, ge=0.25, le=6)
    bottom_border_pt: float = Field(default=1.5, ge=0.25, le=6)
    font_cn: str = "宋体"
    font_en: str = "Times New Roman"
    size_pt: float = Field(default=10.5, ge=5, le=30)
    header_bold: bool = True
    alignment: str = Field(default="center", pattern=r"^(left|center|right)$")
    numeric_alignment: str = Field(default="center", pattern=r"^(left|center|right)$")
    width_pct: float = Field(default=100, ge=20, le=100)
    cell_margin_pt: float = Field(default=3, ge=0, le=20)
    number_precision: int | None = Field(default=None, ge=0, le=8)
    caption: str = Field(default="", max_length=200)


def _border_el(tag: str, pt: float | None):
    el = etree.Element(qn(f"w:{tag}"))
    if pt is None:
        el.set(qn("w:val"), "nil")
    else:
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), str(int(round(pt * 8))))
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), "000000")
    return el


def _apply_three_line_borders(tbl, cfg: ThreeLineConfig):
    tblpr = tbl.find(qn("w:tblPr"))
    if tblpr is None:
        tblpr = etree.Element(qn("w:tblPr"))
        tbl.insert(0, tblpr)
    old = tblpr.find(qn("w:tblBorders"))
    if old is not None:
        tblpr.remove(old)
    borders = etree.SubElement(tblpr, qn("w:tblBorders"))
    borders.append(_border_el("top", cfg.top_border_pt))
    borders.append(_border_el("left", None))
    borders.append(_border_el("bottom", cfg.bottom_border_pt))
    borders.append(_border_el("right", None))
    borders.append(_border_el("insideH", None))
    borders.append(_border_el("insideV", None))

    # table width
    old_w = tblpr.find(qn("w:tblW"))
    if old_w is not None:
        tblpr.remove(old_w)
    tblw = etree.SubElement(tblpr, qn("w:tblW"))
    tblw.set(qn("w:w"), str(int(cfg.width_pct * 50)))
    tblw.set(qn("w:type"), "pct")
    # center the table itself
    set_attr(tblpr, "w:jc", "w:val", "center")
    # cell margins
    old_mar = tblpr.find(qn("w:tblCellMar"))
    if old_mar is not None:
        tblpr.remove(old_mar)
    mar = etree.SubElement(tblpr, qn("w:tblCellMar"))
    for side in ("top", "left", "bottom", "right"):
        el = etree.SubElement(mar, qn(f"w:{side}"))
        el.set(qn("w:w"), str(pt_to_twips(cfg.cell_margin_pt if side in ("top", "bottom") else cfg.cell_margin_pt * 1.5)))
        el.set(qn("w:type"), "dxa")

    rows = tbl.findall(qn("w:tr"))
    for row_i, tr in enumerate(rows):
        for tc in tr.findall(qn("w:tc")):
            tcpr = tc.find(qn("w:tcPr"))
            if tcpr is None:
                tcpr = etree.Element(qn("w:tcPr"))
                tc.insert(0, tcpr)
            old_tcb = tcpr.find(qn("w:tcBorders"))
            if old_tcb is not None:
                tcpr.remove(old_tcb)
            tcb = etree.SubElement(tcpr, qn("w:tcBorders"))
            if row_i == 0:
                tcb.append(_border_el("top", cfg.top_border_pt))
                tcb.append(_border_el("bottom", cfg.header_border_pt))
            elif row_i == len(rows) - 1:
                tcb.append(_border_el("bottom", cfg.bottom_border_pt))
            for side in ("left", "right"):
                tcb.append(_border_el(side, None))
            # vertical alignment center
            set_attr(tcpr, "w:vAlign", "w:val", "center")

            for p in tc.findall(qn("w:p")):
                ppr = get_or_create(p, "w:pPr", 0)
                texts = "".join(t.text or "" for t in p.iter(qn("w:t"))).strip()
                is_num = bool(FLOAT_RE.match(texts))
                align = cfg.numeric_alignment if is_num else cfg.alignment
                if row_i == 0:
                    align = cfg.alignment
                set_attr(ppr, "w:jc", "w:val", align)
                # remove cell paragraph indent/spacing inherited weirdness
                spacing = get_or_create(ppr, "w:spacing")
                spacing.set(qn("w:before"), "0")
                spacing.set(qn("w:after"), "0")
                spacing.set(qn("w:line"), "240")
                spacing.set(qn("w:lineRule"), "auto")
                if cfg.number_precision is not None and is_num and "." in texts:
                    new_text = f"{float(texts):.{cfg.number_precision}f}"
                    ts = [t for t in p.iter(qn("w:t"))]
                    if ts:
                        ts[0].text = new_text
                        for t in ts[1:]:
                            t.text = ""
                for run in p.findall(qn("w:r")):
                    if has_drawing(run):
                        continue
                    rpr = run.find(qn("w:rPr"))
                    if rpr is None:
                        rpr = etree.Element(qn("w:rPr"))
                        run.insert(0, rpr)
                    font = {"east_asia": cfg.font_cn, "latin": cfg.font_en, "size_pt": cfg.size_pt}
                    if row_i == 0:
                        font["bold"] = cfg.header_bold
                    apply_font_to_rpr(rpr, font)


def _table_texts(tbl) -> list[str]:
    return ["".join(t.text or "" for t in tc.iter(qn("w:t"))) for tc in tbl.iter(qn("w:tc"))]


def convert_docx_table(data: bytes, table_index: int, cfg: ThreeLineConfig) -> tuple[bytes, dict]:
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        doc_root = etree.fromstring(zf.read("word/document.xml"))
    body = doc_root.find(qn("w:body"))
    tables = [c for c in body if c.tag == qn("w:tbl")]
    if table_index < 0 or table_index >= len(tables):
        raise ValidationError(f"表格序号超出范围（共 {len(tables)} 个表格）")
    tbl = tables[table_index]
    before = _table_texts(tbl)
    _apply_three_line_borders(tbl, cfg)
    after = _table_texts(tbl)
    if cfg.number_precision is None and before != after:
        raise RuntimeError("验证失败：表格内容发生意外变化")
    if cfg.caption:
        _insert_caption(body, tbl, cfg)
    new_data = rebuild_docx(data, {"word/document.xml": doc_root})
    with zipfile.ZipFile(io.BytesIO(new_data)) as zf:
        if zf.testzip() is not None:
            raise RuntimeError("输出 DOCX ZIP 校验失败")
    return new_data, {"table_index": table_index, "rows": len(tbl.findall(qn('w:tr'))), "cells": len(after)}


def _insert_caption(body, tbl, cfg: ThreeLineConfig):
    cap = etree.Element(qn("w:p"))
    ppr = etree.SubElement(cap, qn("w:pPr"))
    set_attr(ppr, "w:jc", "w:val", "center")
    run = etree.SubElement(cap, qn("w:r"))
    rpr = etree.SubElement(run, qn("w:rPr"))
    apply_font_to_rpr(rpr, {"east_asia": cfg.font_cn, "latin": cfg.font_en, "size_pt": cfg.size_pt, "bold": True})
    t = etree.SubElement(run, qn("w:t"))
    t.text = cfg.caption
    body.insert(list(body).index(tbl), cap)


def build_docx_from_rows(rows: list[list[str]], cfg: ThreeLineConfig, title: str = "") -> bytes:
    from docx import Document

    if not rows or not rows[0]:
        raise ValidationError("表格数据为空")
    doc = Document()
    n_cols = max(len(r) for r in rows)
    table = doc.add_table(rows=len(rows), cols=n_cols)
    for i, row in enumerate(rows):
        for j in range(n_cols):
            table.cell(i, j).text = str(row[j]) if j < len(row) and row[j] is not None else ""
    buf = io.BytesIO()
    doc.save(buf)
    data = buf.getvalue()
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        doc_root = etree.fromstring(zf.read("word/document.xml"))
    body = doc_root.find(qn("w:body"))
    tbl = next(c for c in body if c.tag == qn("w:tbl"))
    _apply_three_line_borders(tbl, cfg)
    if cfg.caption:
        _insert_caption(body, tbl, cfg)
    return rebuild_docx(data, {"word/document.xml": doc_root})


def convert_table_job(db, job) -> dict:
    from app.api.v1.files import register_file
    from app.engines.data.profile import load_dataframe
    from app.infrastructure.storage import local as storage
    from app.models import File, User

    data_in = job.input_data or {}
    file = db.get(File, data_in.get("file_id"))
    if not file:
        raise ValueError("源文件不存在")
    user = db.get(User, job.user_id)
    cfg = ThreeLineConfig.model_validate(data_in.get("config") or {})
    raw = storage.read_bytes(file.storage_key)
    ext = "." + file.original_name.rsplit(".", 1)[-1].lower()
    stem = file.original_name.rsplit(".", 1)[0]

    if ext == ".docx":
        new_data, report = convert_docx_table(raw, int(data_in.get("table_index", 0)), cfg)
        out_name = f"{stem}_三线表.docx"
    elif ext == ".xlsx":
        df = load_dataframe(raw, ext, data_in.get("sheet"))
        header = [str(c) for c in df.columns]
        rows = [header] + [[None if v != v else v for v in row] for row in df.astype(object).values.tolist()]
        rows = [[("" if v is None else str(v)) for v in row] for row in rows]
        new_data = build_docx_from_rows(rows, cfg)
        report = {"source": "excel", "rows": len(rows), "cols": len(header)}
        out_name = f"{stem}_三线表.docx"
    else:
        raise ValueError("三线表转换仅支持 DOCX / XLSX")

    out_file = register_file(db, user, job.project_id, out_name, new_data, "exports", ".docx", source_file_id=file.id)
    return {"output_file_id": out_file.id, "output_name": out_name, "report": report}