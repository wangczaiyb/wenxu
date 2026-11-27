"""Task planner: deterministic intent parsing first; LLM only enriches when configured."""
import re

from app.agents.tools.registry import TOOL_REGISTRY, validate_tool_params
from app.infrastructure.llm.adapter import LLMNotConfigured, chat, llm_status

CN_SIZES = {"初号": 42, "小初": 36, "一号": 26, "小一": 24, "二号": 22, "小二": 18, "三号": 16, "小三": 15, "四号": 14, "小四": 12, "五号": 10.5, "小五": 9, "六号": 7.5, "小六": 6.5, "七号": 5.5, "八号": 5}
CN_FONTS = ("黑体", "宋体", "楷体", "仿宋", "微软雅黑", "华文中宋", "Times New Roman", "Arial")
TARGET_WORDS = {
    "一级标题": "heading_1", "二级标题": "heading_2", "三级标题": "heading_3",
    "主标题": "title", "论文标题": "title", "正文": "body", "图注": "figure_caption", "表注": "table_caption", "参考文献": "references",
}
CHART_WORDS = {"柱状图": "bar", "柱形图": "bar", "折线图": "line", "散点图": "scatter", "箱线图": "box", "箱型图": "box", "热力图": "heatmap"}


def parse_style_overlay(instruction: str) -> dict:
    """Extract explicit Chinese format requirements like 一级标题黑体三号居中."""
    styles: dict[str, dict] = {}
    for word, target in TARGET_WORDS.items():
        for m in re.finditer(re.escape(word) + r"[^。；;，,]{0,40}", instruction):
            seg = m.group(0)
            font: dict = {}
            para: dict = {}
            for f in CN_FONTS:
                if f in seg:
                    font["east_asia" if not f.isascii() else "latin"] = f
            for name, pt in CN_SIZES.items():
                if name in seg:
                    font["size_pt"] = pt
                    break
            m2 = re.search(r"(\d+(?:\.\d+)?)\s*(?:pt|磅|号字)", seg)
            if m2 and "size_pt" not in font:
                font["size_pt"] = float(m2.group(1))
            if "居中" in seg:
                para["alignment"] = "center"
            elif "左对齐" in seg:
                para["alignment"] = "left"
            elif "右对齐" in seg:
                para["alignment"] = "right"
            elif "两端对齐" in seg:
                para["alignment"] = "justify"
            if "加粗" in seg or "粗体" in seg:
                font["bold"] = True
            m3 = re.search(r"(\d+(?:\.\d+)?)\s*倍行距", seg)
            if m3:
                para["line_spacing_multiple"] = float(m3.group(1))
            m4 = re.search(r"首行缩进\s*(\d+(?:\.\d+)?)\s*(?:字符|个字)", seg)
            if m4:
                para["first_line_indent_chars"] = float(m4.group(1))
            if font or para:
                entry = styles.setdefault(target, {})
                if font:
                    entry.setdefault("font", {}).update(font)
                if para:
                    entry.setdefault("paragraph", {}).update(para)
    # line spacing without an attached target belongs to body (e.g. "...正文宋体小四，1.5倍行距")
    has_ls = any("line_spacing_multiple" in (v.get("paragraph") or {}) for v in styles.values())
    if not has_ls:
        m = re.search(r"(\d+(?:\.\d+)?)\s*倍行距", instruction)
        if m:
            if "正文" in instruction or not styles:
                styles.setdefault("body", {}).setdefault("paragraph", {})["line_spacing_multiple"] = float(m.group(1))
    return styles


def _pick_file(files: list[dict], kinds: tuple[str, ...], exclude_ids: set | None = None) -> dict | None:
    for f in files:
        if exclude_ids and f["id"] in exclude_ids:
            continue
        ext = f["original_name"].rsplit(".", 1)[-1].lower()
        if ext in kinds:
            return f
    return None


def build_plan(instruction: str, files: list[dict], llm_allowed: bool = True) -> dict:
    """files: [{id, original_name}] attached or recent user files, newest first."""
    text = instruction.strip()
    steps: list[dict] = []
    notes: list[str] = []
    docx = _pick_file(files, ("docx",))
    data_file = _pick_file(files, ("csv", "xlsx"))
    overlay = parse_style_overlay(text)

    wants_template_extract = bool(re.search(r"(提取|解析|识别).{0,8}(模板|规范)|模板.{0,6}(提取|解析|规范)", text))
    wants_format = bool(re.search(r"排版|按照.{0,10}模板|规范.{0,4}(修改|处理|应用)|修改.{0,8}(标题|正文|字体|行距|格式)|格式.{0,4}(修改|处理|应用|调整|统一)|黑体|宋体|行距|字号", text))
    wants_audit = bool(re.search(r"检查|审查|检测|质量|问题|编号|标点|引用", text))
    chart_type = next((v for k, v in CHART_WORDS.items() if k in text), None)
    wants_chart = bool(re.search(r"生成.{0,6}(图|图表)|绘制|绘图|画.{0,4}图", text)) and not wants_audit
    wants_table = bool(re.search(r"三线表|表格.{0,6}(转换|规范|转)", text))
    wants_profile = bool(re.search(r"数据.{0,4}(分析|统计|预览|概况)|描述性统计", text))

    if wants_template_extract and docx:
        template_file = docx if re.search(r"模板", text) and len([f for f in files if f["original_name"].lower().endswith(".docx")]) == 1 else _pick_file(files, ("docx",))
        steps.append({"tool": "template.extract", "params": {"file_id": template_file["id"], "name": template_file["original_name"].rsplit(".", 1)[0]}, "description": f"反向解析模板「{template_file['original_name']}」提取格式规范"})
        if not wants_format:
            return _finish(steps, notes, text)

    if wants_chart:
        if not data_file:
            notes.append("未找到 CSV/XLSX 数据文件，请先上传数据文件再执行绘图任务")
        else:
            ct = chart_type or "bar"
            spec = {"chart_type": ct, "chart_name": f"Agent 生成 {ct}", "y_fields": [], "theme_id": "sci_blue"}
            steps.append({"tool": "data.profile", "params": {"file_id": data_file["id"]}, "description": f"解析数据文件「{data_file['original_name']}」识别字段"})
            steps.append({"tool": "chart.generate", "params": {"source_file_id": data_file["id"], "spec": spec, "__auto_fields__": True}, "description": f"基于真实数据生成{ct}图表（自动选择数值字段）"})
        return _finish(steps, notes, text)

    if wants_table:
        target = docx or data_file
        if not target:
            notes.append("未找到含表格的 DOCX 或 Excel 文件，请先上传")
        else:
            steps.append({"tool": "table.convert", "params": {"file_id": target["id"], "table_index": 0, "config": {}}, "description": f"将「{target['original_name']}」的第一个表格转换为三线表并导出 DOCX"})
        return _finish(steps, notes, text)

    if wants_profile and data_file:
        steps.append({"tool": "data.profile", "params": {"file_id": data_file["id"]}, "description": f"对「{data_file['original_name']}」执行数据画像与描述性统计"})
        return _finish(steps, notes, text)

    if wants_format and not wants_audit:
        if not docx:
            notes.append("未找到 DOCX 文档，请先上传论文文件")
        else:
            doc_files = [f for f in files if f["original_name"].lower().endswith(".docx")]
            template_file = None
            paper_file = docx
            if len(doc_files) >= 2 and re.search(r"模板", text):
                template_file = next((f for f in doc_files if re.search(r"模板|template|规范", f["original_name"], re.IGNORECASE)), doc_files[-1])
                paper_file = next((f for f in doc_files if f["id"] != template_file["id"]), docx)
            if template_file:
                steps.append({"tool": "template.extract", "params": {"file_id": template_file["id"], "name": template_file["original_name"].rsplit(".", 1)[0]}, "description": f"提取模板「{template_file['original_name']}」规范"})
                steps.append({"tool": "format.diff", "params": {"file_id": paper_file["id"], "__template_from_step__": 0, "ruleset": {"styles": overlay} if overlay else None}, "description": "计算格式差异并展示修改范围"})
                steps.append({"tool": "format.apply", "params": {"file_id": paper_file["id"], "__template_from_step__": 0, "ruleset": {"styles": overlay} if overlay else None, "scope": "all"}, "description": f"按模板规范修改「{paper_file['original_name']}」格式"})
            else:
                ruleset = {"name": "Agent 指令规范", "styles": overlay} if overlay else None
                if not ruleset:
                    notes.append("指令未包含具体格式要求且未提供模板，将仅执行结构解析；请补充如「一级标题黑体三号居中，正文宋体小四1.5倍行距」")
                    steps.append({"tool": "document.inspect", "params": {"file_id": paper_file["id"]}, "description": "解析文档结构"})
                else:
                    steps.append({"tool": "format.diff", "params": {"file_id": paper_file["id"], "ruleset": ruleset}, "description": "计算格式差异"})
                    steps.append({"tool": "format.apply", "params": {"file_id": paper_file["id"], "ruleset": ruleset, "scope": "all"}, "description": "按指令要求修改格式"})
            steps.append({"tool": "export.document", "params": {"__from_previous_output__": True}, "description": "生成新文档下载入口"})
        return _finish(steps, notes, text)

    if wants_audit:
        if not docx:
            notes.append("未找到 DOCX 文档，请先上传论文文件")
        else:
            steps.append({"tool": "audit.run", "params": {"file_id": docx["id"]}, "description": f"对「{docx['original_name']}」执行标点/编号/图表引用/格式检查"})
        return _finish(steps, notes, text)

    if docx:
        steps.append({"tool": "document.inspect", "params": {"file_id": docx["id"]}, "description": f"解析文档「{docx['original_name']}」的结构与样式"})
    elif data_file:
        steps.append({"tool": "data.profile", "params": {"file_id": data_file["id"]}, "description": f"解析数据文件「{data_file['original_name']}」"})
    else:
        notes.append("未识别到明确任务意图，也没有可用文件。请上传文件并说明需求，例如「检查这份论文的格式问题」")
    return _finish(steps, notes, text)


def _finish(steps, notes, instruction) -> dict:
    llm = llm_status()
    for idx, step in enumerate(steps, 1):
        step["step"] = idx
        step.setdefault("title", step.get("description") or step["tool"])
    plan = {
        "instruction": instruction,
        "steps": steps,
        "notes": notes,
        "planner": "deterministic-rules",
        "llm": llm,
        "available_tools": list(TOOL_REGISTRY.keys()),
    }
    return plan


def validate_plan(plan: dict) -> list[str]:
    errors = []
    for i, step in enumerate(plan.get("steps", [])):
        tool = step.get("tool")
        if tool not in TOOL_REGISTRY:
            errors.append(f"步骤 {i + 1}: 未注册工具 {tool}")
            continue
        params = {k: v for k, v in (step.get("params") or {}).items() if not k.startswith("__")}
        if tool == "export.document" and step.get("params", {}).get("__from_previous_output__"):
            continue
        if tool == "chart.generate" and step.get("params", {}).get("__auto_fields__"):
            spec = dict(params.get("spec") or {})
            spec.setdefault("y_fields", ["__placeholder__"])
            params["spec"] = spec
        if tool in ("format.diff", "format.apply") and step.get("params", {}).get("__template_from_step__") is not None:
            params.setdefault("template_id", "__pending__")
        try:
            validate_tool_params(tool, params)
        except Exception as exc:
            errors.append(f"步骤 {i + 1} ({tool}): 参数校验失败 {exc}")
    return errors