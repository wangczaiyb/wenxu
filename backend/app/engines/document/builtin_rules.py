"""Built-in example rule sets. 平台示例规范，非任何学校/期刊官方模板。"""

BUILTIN_TEMPLATES = [
    {
        "name": "通用本科毕业论文示例规范",
        "category": "undergraduate",
        "description": "平台示例规范：黑体标题、宋体小四正文、1.5 倍行距、A4 页面。非任何学校官方模板。",
        "rule_config": {
            "schema_version": "1.0",
            "name": "通用本科毕业论文示例规范",
            "page": {"size": "A4", "orientation": "portrait", "margin_top_mm": 25, "margin_bottom_mm": 25, "margin_left_mm": 30, "margin_right_mm": 25},
            "styles": {
                "title": {"font": {"east_asia": "黑体", "latin": "Arial", "size_pt": 22, "bold": True}, "paragraph": {"alignment": "center", "before_pt": 24, "after_pt": 18, "line_spacing_multiple": 1.5}},
                "heading_1": {"font": {"east_asia": "黑体", "latin": "Arial", "size_pt": 16, "bold": True}, "paragraph": {"alignment": "center", "before_pt": 18, "after_pt": 12, "line_spacing_multiple": 1.5}},
                "heading_2": {"font": {"east_asia": "黑体", "latin": "Arial", "size_pt": 14, "bold": True}, "paragraph": {"alignment": "left", "before_pt": 12, "after_pt": 6, "line_spacing_multiple": 1.5}},
                "heading_3": {"font": {"east_asia": "黑体", "latin": "Arial", "size_pt": 12, "bold": True}, "paragraph": {"alignment": "left", "before_pt": 6, "after_pt": 3, "line_spacing_multiple": 1.5}},
                "body": {"font": {"east_asia": "宋体", "latin": "Times New Roman", "size_pt": 12, "bold": False}, "paragraph": {"alignment": "justify", "first_line_indent_chars": 2, "line_spacing_multiple": 1.5}},
                "figure_caption": {"font": {"east_asia": "宋体", "latin": "Times New Roman", "size_pt": 10.5, "bold": False}, "paragraph": {"alignment": "center", "before_pt": 6, "after_pt": 12, "line_spacing_multiple": 1.0}},
                "table_caption": {"font": {"east_asia": "宋体", "latin": "Times New Roman", "size_pt": 10.5, "bold": False}, "paragraph": {"alignment": "center", "before_pt": 12, "after_pt": 6, "line_spacing_multiple": 1.0}},
                "table": {"font": {"east_asia": "宋体", "latin": "Times New Roman", "size_pt": 10.5}, "paragraph": {"alignment": "center", "line_spacing_multiple": 1.0}},
                "references": {"font": {"east_asia": "宋体", "latin": "Times New Roman", "size_pt": 10.5}, "paragraph": {"alignment": "justify", "line_spacing_multiple": 1.25}},
            },
        },
    },
    {
        "name": "通用 SCI 单栏论文示例规范",
        "category": "sci",
        "description": "平台示例规范：Times New Roman 12pt、双倍行距、左对齐。非任何期刊官方模板。",
        "rule_config": {
            "schema_version": "1.0",
            "name": "通用 SCI 单栏论文示例规范",
            "page": {"size": "A4", "orientation": "portrait", "margin_top_mm": 25.4, "margin_bottom_mm": 25.4, "margin_left_mm": 25.4, "margin_right_mm": 25.4},
            "styles": {
                "title": {"font": {"east_asia": "宋体", "latin": "Times New Roman", "size_pt": 16, "bold": True}, "paragraph": {"alignment": "left", "after_pt": 12, "line_spacing_multiple": 2.0}},
                "heading_1": {"font": {"east_asia": "黑体", "latin": "Times New Roman", "size_pt": 14, "bold": True}, "paragraph": {"alignment": "left", "before_pt": 12, "after_pt": 6, "line_spacing_multiple": 2.0}},
                "heading_2": {"font": {"east_asia": "黑体", "latin": "Times New Roman", "size_pt": 12, "bold": True, "italic": True}, "paragraph": {"alignment": "left", "before_pt": 12, "after_pt": 6, "line_spacing_multiple": 2.0}},
                "heading_3": {"font": {"east_asia": "黑体", "latin": "Times New Roman", "size_pt": 12, "bold": False, "italic": True}, "paragraph": {"alignment": "left", "before_pt": 6, "after_pt": 3, "line_spacing_multiple": 2.0}},
                "body": {"font": {"east_asia": "宋体", "latin": "Times New Roman", "size_pt": 12}, "paragraph": {"alignment": "left", "line_spacing_multiple": 2.0}},
                "figure_caption": {"font": {"east_asia": "宋体", "latin": "Times New Roman", "size_pt": 10}, "paragraph": {"alignment": "left", "line_spacing_multiple": 2.0}},
                "table_caption": {"font": {"east_asia": "宋体", "latin": "Times New Roman", "size_pt": 10}, "paragraph": {"alignment": "left", "line_spacing_multiple": 2.0}},
                "table": {"font": {"east_asia": "宋体", "latin": "Times New Roman", "size_pt": 10}, "paragraph": {"alignment": "center", "line_spacing_multiple": 1.0}},
                "references": {"font": {"east_asia": "宋体", "latin": "Times New Roman", "size_pt": 10}, "paragraph": {"alignment": "left", "line_spacing_multiple": 1.0}},
            },
        },
    },
    {
        "name": "通用竞赛报告示例规范",
        "category": "competition",
        "description": "平台示例规范：适用于数学建模/创新创业竞赛报告。黑体标题、宋体小四正文。非官方模板。",
        "rule_config": {
            "schema_version": "1.0",
            "name": "通用竞赛报告示例规范",
            "page": {"size": "A4", "orientation": "portrait", "margin_top_mm": 25, "margin_bottom_mm": 25, "margin_left_mm": 25, "margin_right_mm": 25},
            "styles": {
                "title": {"font": {"east_asia": "黑体", "latin": "Arial", "size_pt": 18, "bold": True}, "paragraph": {"alignment": "center", "before_pt": 12, "after_pt": 12, "line_spacing_multiple": 1.5}},
                "heading_1": {"font": {"east_asia": "黑体", "latin": "Arial", "size_pt": 15, "bold": True}, "paragraph": {"alignment": "left", "before_pt": 12, "after_pt": 6, "line_spacing_multiple": 1.5}},
                "heading_2": {"font": {"east_asia": "黑体", "latin": "Arial", "size_pt": 14, "bold": True}, "paragraph": {"alignment": "left", "before_pt": 6, "after_pt": 3, "line_spacing_multiple": 1.5}},
                "heading_3": {"font": {"east_asia": "黑体", "latin": "Arial", "size_pt": 12, "bold": True}, "paragraph": {"alignment": "left", "before_pt": 6, "after_pt": 3, "line_spacing_multiple": 1.5}},
                "body": {"font": {"east_asia": "宋体", "latin": "Times New Roman", "size_pt": 12}, "paragraph": {"alignment": "justify", "first_line_indent_chars": 2, "line_spacing_multiple": 1.5}},
                "figure_caption": {"font": {"east_asia": "宋体", "latin": "Times New Roman", "size_pt": 10.5}, "paragraph": {"alignment": "center", "line_spacing_multiple": 1.0}},
                "table_caption": {"font": {"east_asia": "宋体", "latin": "Times New Roman", "size_pt": 10.5}, "paragraph": {"alignment": "center", "line_spacing_multiple": 1.0}},
                "table": {"font": {"east_asia": "宋体", "latin": "Times New Roman", "size_pt": 10.5}, "paragraph": {"alignment": "center", "line_spacing_multiple": 1.0}},
                "references": {"font": {"east_asia": "宋体", "latin": "Times New Roman", "size_pt": 10.5}, "paragraph": {"alignment": "justify", "line_spacing_multiple": 1.25}},
            },
        },
    },
]