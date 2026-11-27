"""Validate theme tokens before they reach renderers."""
import math

from matplotlib.colors import is_color_like

from app.engines.visual.themes import BUILTIN_THEMES, DESIGN_SYSTEM


def validate_theme_config(config: dict) -> dict:
    allowed = set(DESIGN_SYSTEM) | {key for theme in BUILTIN_THEMES for key in theme["config"]}
    cleaned = {}
    for key, value in config.items():
        if key not in allowed:
            raise ValueError(f"未知主题参数: {key}")
        if value is None:
            continue
        if key == "palette":
            if not isinstance(value, list) or not 1 <= len(value) <= 64 or any(not isinstance(c, str) or not is_color_like(c) for c in value):
                raise ValueError("调色板需要 1 至 64 个有效颜色")
        elif key in {"primary", "secondary", "accent", "background", "grid_color", "text_color", "muted_color", "axis_color", "marker_edge"}:
            if not isinstance(value, str) or not is_color_like(value):
                raise ValueError(f"主题颜色无效: {key}")
        elif key in {"font_cn", "font_en", "heatmap_cmap", "legend_loc", "tick_direction"}:
            if not isinstance(value, str) or not 1 <= len(value) <= 150 or any(ch in value for ch in '<>"{}'):
                raise ValueError(f"主题文字参数无效: {key}")
        elif key in {"spines_top", "spines_right"}:
            if not isinstance(value, bool):
                raise ValueError(f"主题开关必须为布尔值: {key}")
        else:
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not 0 <= value <= 100:
                raise ValueError(f"主题数值参数超出范围: {key}")
            if key != "tick_length" and value == 0:
                raise ValueError(f"主题参数必须大于 0: {key}")
        cleaned[key] = value
    return cleaned
