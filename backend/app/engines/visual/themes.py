"""Scientific design system: professional themes + shared visual tokens.

All chart rendering reads its typography, palette, axis, legend and export
tokens from these theme configs; Matplotlib defaults are never used directly.
"""

# Shared typography / geometry baseline for the Scientific Design System.
DESIGN_SYSTEM = {
    "font_cn": "SimHei",
    "font_en": "Arial",
    "title_size": 11.0,          # pt, journal figure titles
    "axis_size": 9.0,            # axis label size
    "tick_size": 8.0,
    "legend_size": 8.0,
    "annotation_size": 7.0,
    "line_width": 1.4,
    "grid_width": 0.5,
    "axis_width": 0.9,
    "tick_length": 3.5,
    "tick_direction": "out",
    "marker_size": 4.5,
    "marker_edge": "#FFFFFF",
    "spines_top": False,
    "spines_right": False,
    "legend_loc": "best",
    "heatmap_cmap": "Blues",
}

BUILTIN_THEMES = [
    {
        "id": "nature",
        "name": "Nature 低饱和学术",
        "config": {
            "palette": ["#3B6E8F", "#7FA8A0", "#C7A17A", "#9A7FB3", "#C97B84", "#6E8B74", "#B8A96B", "#5E7694"],
            "primary": "#3B6E8F", "secondary": "#7FA8A0", "accent": "#C7A17A",
            "background": "#FFFFFF", "grid_color": "#E8EBEE", "text_color": "#222222",
            "muted_color": "#6B7280", "axis_color": "#333333",
            "font_cn": "SimHei", "font_en": "Arial",
            "title_size": 10.5, "axis_size": 9.0, "tick_size": 8.0, "legend_size": 8.0,
            "line_width": 1.3, "grid_width": 0.5, "axis_width": 0.8,
            "tick_length": 3.5, "tick_direction": "out", "marker_size": 4.2,
            "legend_loc": "best", "heatmap_cmap": "Blues",
            "spines_top": False, "spines_right": False,
        },
    },
    {
        "id": "biomedical",
        "name": "Biomedical 生物医学",
        "config": {
            "palette": ["#2E86AB", "#E07A5F", "#81B29A", "#9B5DE5", "#F2CC8F", "#3D5A80", "#A8DADC", "#6D597A"],
            "primary": "#2E86AB", "secondary": "#E07A5F", "accent": "#81B29A",
            "background": "#FFFFFF", "grid_color": "#E9EDF0", "text_color": "#1F2A33",
            "muted_color": "#6C7A89", "axis_color": "#34424F",
            "font_cn": "SimHei", "font_en": "Arial",
            "title_size": 10.5, "axis_size": 9.0, "tick_size": 8.0, "legend_size": 8.0,
            "line_width": 1.4, "grid_width": 0.5, "axis_width": 0.8,
            "tick_length": 3.5, "tick_direction": "out", "marker_size": 4.5,
            "legend_loc": "best", "heatmap_cmap": "YlGnBu",
            "spines_top": False, "spines_right": False,
        },
    },
    {
        "id": "cs",
        "name": "Computer Science 计算机",
        "config": {
            "palette": ["#2563EB", "#7C3AED", "#0891B2", "#F59E0B", "#10B981", "#EF4444", "#6366F1", "#14B8A6"],
            "primary": "#2563EB", "secondary": "#7C3AED", "accent": "#F59E0B",
            "background": "#FFFFFF", "grid_color": "#E7EAF0", "text_color": "#1E2433",
            "muted_color": "#64748B", "axis_color": "#334155",
            "font_cn": "SimHei", "font_en": "Arial",
            "title_size": 10.5, "axis_size": 9.0, "tick_size": 8.0, "legend_size": 8.0,
            "line_width": 1.5, "grid_width": 0.5, "axis_width": 0.9,
            "tick_length": 3.5, "tick_direction": "out", "marker_size": 4.5,
            "legend_loc": "best", "heatmap_cmap": "viridis",
            "spines_top": False, "spines_right": False,
        },
    },
    {
        "id": "engineering",
        "name": "Engineering 工程技术",
        "config": {
            "palette": ["#1F3B73", "#E07B39", "#1B7F79", "#7F8C8D", "#B03A2E", "#2E86C1", "#CA6F1E", "#5D6D7E"],
            "primary": "#1F3B73", "secondary": "#E07B39", "accent": "#1B7F79",
            "background": "#FFFFFF", "grid_color": "#DDE1E5", "text_color": "#17202A",
            "muted_color": "#626E7A", "axis_color": "#17202A",
            "font_cn": "SimHei", "font_en": "Arial",
            "title_size": 10.5, "axis_size": 9.0, "tick_size": 8.0, "legend_size": 8.0,
            "line_width": 1.5, "grid_width": 0.5, "axis_width": 1.0,
            "tick_length": 4.0, "tick_direction": "out", "marker_size": 4.5,
            "legend_loc": "best", "heatmap_cmap": "viridis",
            "spines_top": True, "spines_right": True,
        },
    },
    {
        "id": "mono",
        "name": "Monochrome 黑白学术",
        "config": {
            "palette": ["#1A1A1A", "#4D4D4D", "#7A7A7A", "#A6A6A6", "#333333", "#666666", "#8C8C8C", "#BFBFBF"],
            "primary": "#1A1A1A", "secondary": "#4D4D4D", "accent": "#7A7A7A",
            "background": "#FFFFFF", "grid_color": "#DDDDDD", "text_color": "#111111",
            "muted_color": "#666666", "axis_color": "#111111",
            "font_cn": "SimHei", "font_en": "Arial",
            "title_size": 10.5, "axis_size": 9.0, "tick_size": 8.0, "legend_size": 8.0,
            "line_width": 1.3, "grid_width": 0.5, "axis_width": 0.8,
            "tick_length": 3.5, "tick_direction": "out", "marker_size": 4.2,
            "legend_loc": "best", "heatmap_cmap": "Greys",
            "spines_top": False, "spines_right": False,
        },
    },
    {
        "id": "colorblind",
        "name": "Colorblind-safe 色觉友好",
        "config": {
            "palette": ["#0072B2", "#E69F00", "#009E73", "#D55E00", "#CC79A7", "#56B4E9", "#F0E442", "#000000"],
            "primary": "#0072B2", "secondary": "#E69F00", "accent": "#009E73",
            "background": "#FFFFFF", "grid_color": "#E6E6E6", "text_color": "#1A1A1A",
            "muted_color": "#666666", "axis_color": "#1A1A1A",
            "font_cn": "SimHei", "font_en": "Arial",
            "title_size": 10.5, "axis_size": 9.0, "tick_size": 8.0, "legend_size": 8.0,
            "line_width": 1.5, "grid_width": 0.5, "axis_width": 0.9,
            "tick_length": 3.5, "tick_direction": "out", "marker_size": 4.5,
            "legend_loc": "best", "heatmap_cmap": "viridis",
            "spines_top": False, "spines_right": False,
        },
    },
    # ---- legacy ids kept for backward compatibility / previous saved charts ----
    {
        "id": "sci_blue",
        "name": "SCI 蓝灰学术",
        "config": {
            "palette": ["#245BDB", "#5B8DEF", "#17A6A0", "#7C93B8", "#D99A35", "#8A6FD1", "#4FB3BF", "#9AA7B8"],
            "primary": "#245BDB", "secondary": "#17A6A0", "accent": "#D99A35",
            "background": "#FFFFFF", "grid_color": "#D9DEE7", "text_color": "#263445",
            "muted_color": "#748094", "axis_color": "#263445",
            "font_cn": "SimHei", "font_en": "DejaVu Sans",
            "title_size": 12.0, "axis_size": 10.0, "tick_size": 9.0, "legend_size": 9.0,
            "line_width": 1.5, "grid_width": 0.6, "axis_width": 0.9,
            "tick_length": 3.5, "tick_direction": "out", "marker_size": 4.5,
            "legend_loc": "best", "heatmap_cmap": "Blues",
            "spines_top": False, "spines_right": False,
        },
    },
    {
        "id": "bio_soft",
        "name": "生物医学柔和（旧版）",
        "config": {
            "palette": ["#4C9F70", "#E8927C", "#7FB3D5", "#C39BD3", "#F7DC6F", "#85C1E9"],
            "primary": "#4C9F70", "secondary": "#E8927C", "accent": "#7FB3D5",
            "background": "#FFFFFF", "grid_color": "#E5E8E8", "text_color": "#2C3E50",
            "muted_color": "#6C7A89", "axis_color": "#2C3E50",
            "font_cn": "SimHei", "font_en": "DejaVu Sans",
            "title_size": 12.0, "axis_size": 10.0, "tick_size": 9.0, "legend_size": 9.0,
            "line_width": 1.5, "grid_width": 0.6, "axis_width": 0.9,
            "tick_length": 3.5, "tick_direction": "out", "marker_size": 5.0,
            "legend_loc": "best", "heatmap_cmap": "YlGnBu",
            "spines_top": False, "spines_right": False,
        },
    },
    {
        "id": "business",
        "name": "商业分析",
        "config": {
            "palette": ["#0F6CBD", "#2AA198", "#F2A93B", "#E4572E", "#6A4C93", "#4C956C"],
            "primary": "#0F6CBD", "secondary": "#2AA198", "accent": "#F2A93B",
            "background": "#FFFFFF", "grid_color": "#E3E8EF", "text_color": "#1F2937",
            "muted_color": "#6B7280", "axis_color": "#1F2937",
            "font_cn": "SimHei", "font_en": "DejaVu Sans",
            "title_size": 12.0, "axis_size": 10.0, "tick_size": 9.0, "legend_size": 9.0,
            "line_width": 1.6, "grid_width": 0.6, "axis_width": 0.9,
            "tick_length": 3.5, "tick_direction": "out", "marker_size": 5.0,
            "legend_loc": "best", "heatmap_cmap": "RdYlBu_r",
            "spines_top": False, "spines_right": False,
        },
    },
]

THEME_BY_ID = {t["id"]: t for t in BUILTIN_THEMES}