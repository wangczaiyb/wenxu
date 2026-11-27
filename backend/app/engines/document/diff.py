"""Diff Engine: compare effective styles against a target RuleSet."""
from app.engines.document.rules import RuleSet, SCOPE_TARGETS

FONT_LABELS = {
    "east_asia": "中文字体", "latin": "英文字体", "size_pt": "字号(pt)",
    "bold": "粗体", "italic": "斜体", "color": "颜色", "char_spacing_pt": "字间距(pt)",
}
PARA_LABELS = {
    "alignment": "对齐方式", "line_spacing_multiple": "行距(倍数)", "line_spacing_pt": "行距(固定pt)",
    "before_pt": "段前(pt)", "after_pt": "段后(pt)",
    "first_line_indent_chars": "首行缩进(字符)", "first_line_indent_pt": "首行缩进(pt)",
    "left_indent_pt": "左缩进(pt)", "right_indent_pt": "右缩进(pt)",
}
ALIGN_LABELS = {"left": "左对齐", "center": "居中", "right": "右对齐", "justify": "两端对齐"}


def _fmt(key, value):
    if value is None:
        return "unknown"
    if key == "alignment":
        return ALIGN_LABELS.get(value, value)
    if isinstance(value, bool):
        return "是" if value else "否"
    return str(value)


def _severity(key: str) -> str:
    if key in ("size_pt", "east_asia", "latin", "line_spacing_multiple", "line_spacing_pt"):
        return "high"
    if key in ("bold", "alignment", "first_line_indent_chars", "first_line_indent_pt"):
        return "medium"
    return "low"


def compute_diff(structure: dict, ruleset: RuleSet, scope: str = "all") -> dict:
    targets = SCOPE_TARGETS.get(scope, SCOPE_TARGETS["all"])
    diffs = []
    checked = 0
    for el in structure.get("elements", []):
        etype = el.get("element_type")
        if etype not in targets or etype not in ruleset.styles:
            continue
        if etype == "table":
            continue
        rule = ruleset.styles[etype]
        eff = el.get("effective_style") or {}
        checked += 1
        for group, labels, rule_obj in (("font", FONT_LABELS, rule.font), ("paragraph", PARA_LABELS, rule.paragraph)):
            target_vals = rule_obj.model_dump(exclude_none=True)
            current = eff.get(group, {})
            for key, target in target_vals.items():
                if key == "line_spacing_multiple" and "line_spacing_pt" in current and current.get("line_spacing_pt") is not None:
                    cur = current.get("line_spacing_pt")
                    cur_key = "line_spacing_pt"
                elif key == "line_spacing_pt" and current.get("line_spacing_multiple") is not None:
                    cur = current.get("line_spacing_multiple")
                    cur_key = "line_spacing_multiple"
                else:
                    cur = current.get(key)
                    cur_key = key
                if cur is None:
                    equal = False
                elif isinstance(target, float) and isinstance(cur, (int, float)):
                    equal = abs(target - cur) < 0.01
                else:
                    equal = target == cur
                if not equal:
                    diffs.append({
                        "element_id": el["element_id"],
                        "paragraph_index": el.get("paragraph_index"),
                        "element_type": etype,
                        "text_preview": (el.get("text") or "")[:50],
                        "property": key,
                        "property_label": labels.get(key, key),
                        "current_value": _fmt(cur_key, cur),
                        "target_value": _fmt(key, target),
                        "severity": _severity(key),
                        "suggested_action": f"将{labels.get(key, key)}设置为 {_fmt(key, target)}",
                    })
    # page diff
    if ruleset.page and "all" == scope:
        page = structure.get("page", {})
        for key, label in (("margin_top_mm", "上边距(mm)"), ("margin_bottom_mm", "下边距(mm)"), ("margin_left_mm", "左边距(mm)"), ("margin_right_mm", "右边距(mm)")):
            target = getattr(ruleset.page, key)
            cur = page.get(key)
            if target is not None and (cur is None or abs(cur - target) > 0.5):
                diffs.append({
                    "element_id": "page", "paragraph_index": None, "element_type": "page",
                    "text_preview": "页面设置", "property": key, "property_label": label,
                    "current_value": _fmt(key, cur), "target_value": _fmt(key, target),
                    "severity": "medium", "suggested_action": f"将{label}设置为 {target}",
                })
    return {
        "diff_count": len(diffs),
        "checked_elements": checked,
        "high_count": sum(1 for d in diffs if d["severity"] == "high"),
        "diffs": diffs,
    }