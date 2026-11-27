"""Professional scientific chart engine.

Real data -> publication-grade SVG / PDF / PNG / TIFF figures.
All visual decisions come from the Scientific Design System (themes.py) plus
explicit ChartSpec controls; Matplotlib defaults are never used directly.
"""
import io
import math
import re
import warnings as pywarnings

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib import font_manager  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402
from pydantic import BaseModel, ConfigDict, Field, model_validator  # noqa: E402

from app.core.errors import ValidationError  # noqa: E402
from app.engines.visual.themes import DESIGN_SYSTEM, THEME_BY_ID  # noqa: E402

CHART_TYPES = (
    "bar", "line", "scatter", "box", "heatmap",
    "violin", "errorbar", "correlation", "roc", "pr", "confusion", "survival", "multi",
)
BASIC_TYPES = ("bar", "line", "scatter", "box", "heatmap")
PANEL_TYPES = ("bar", "line", "scatter", "box", "heatmap", "violin", "errorbar", "correlation")
FIGURE_FORMATS = ("svg", "pdf", "png", "tiff")
MAX_RENDER_PIXELS = 40_000_000
MAX_DATA_ROWS = 100_000


class PanelSpec(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)
    chart_type: str = "bar"
    x_field: str | None = None
    y_fields: list[str] = Field(default_factory=list)
    group_field: str | None = None
    title: str = ""
    source_file_id: str | None = Field(default=None, min_length=1, max_length=64)
    source_sheet: str | None = Field(default=None, min_length=1, max_length=200)
    x_label: str | None = Field(default=None, max_length=500)
    y_label: str | None = Field(default=None, max_length=500)
    x_range: list[float] | None = None
    y_range: list[float] | None = None
    legend_show: bool | None = None

    @model_validator(mode="after")
    def check_panel(self):
        if self.chart_type not in PANEL_TYPES:
            raise ValueError(f"子图类型必须是 {PANEL_TYPES} 之一")
        if self.chart_type != "heatmap" and not self.y_fields:
            raise ValueError("子图至少需要一个 Y 字段")
        if self.chart_type == "scatter" and (not self.x_field or len(self.y_fields) != 1):
            raise ValueError("散点子图需要 X 与一个 Y 字段")
        if self.chart_type == "correlation" and len(self.y_fields) < 2:
            raise ValueError("相关性子图至少需要两个数值字段")
        for key, rng in (("x_range", self.x_range), ("y_range", self.y_range)):
            if rng is not None and rng != [] and (len(rng) != 2 or not all(math.isfinite(v) for v in rng) or rng[0] >= rng[1]):
                raise ValueError(f"子图 {key} 必须为 [min,max]；null继承、[]自动范围")
        return self


class ChartSpecModel(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)
    chart_name: str = Field(default="未命名图表", max_length=200)
    chart_type: str
    source_sheet: str | None = None
    x_field: str | None = None
    y_fields: list[str] = Field(default_factory=list)
    group_field: str | None = None
    theme_id: str = "nature"
    theme_overrides: dict = Field(default_factory=dict)
    width_in: float = Field(default=3.5, ge=2, le=30)
    height_in: float = Field(default=2.7, ge=1.2, le=30)
    dpi: int = Field(default=300, ge=72, le=1200)
    title: str = ""
    x_label: str = ""
    y_label: str = ""

    # typography
    title_size: float | None = Field(default=None, ge=5, le=40)
    axis_label_size: float | None = Field(default=None, ge=5, le=30)
    tick_label_size: float | None = Field(default=None, ge=4, le=24)
    legend_fontsize: float | None = Field(default=None, ge=4, le=24)

    # axes
    x_rotation: float | None = Field(default=None, ge=-90, le=90)
    x_range: list[float] | None = None
    y_range: list[float] | None = None
    x_format: str = ""
    y_format: str = ""
    axis_linewidth: float | None = Field(default=None, ge=0.2, le=6)
    tick_length: float | None = Field(default=None, ge=0, le=20)
    tick_direction: str | None = Field(default=None, pattern=r"^(out|in|inout)$")
    show_left_spine: bool = True
    show_bottom_spine: bool = True
    show_top_spine: bool | None = None
    show_right_spine: bool | None = None
    grid_show: bool = True
    grid_axis: str = Field(default="both", pattern=r"^(both|x|y|none)$")

    # legend
    legend_show: bool = True
    legend_loc: str | None = None
    legend_ncol: int = Field(default=1, ge=1, le=8)
    legend_frame: bool = False
    legend_marker_scale: float = Field(default=1.0, ge=0.2, le=5)
    legend_title: str = ""
    legend_labelspacing: float = Field(default=0.4, ge=0, le=3)
    legend_columnspacing: float = Field(default=1.0, ge=0, le=5)

    # data encodings
    bar_mode: str = Field(default="grouped", pattern=r"^(grouped|stacked)$")
    bar_labels: bool = False
    error_bars: bool = False
    error_type: str = Field(default="sd", pattern=r"^(sd|sem|ci95)$")
    show_n: bool = False
    data_labels: bool = False
    significance_pairs: list[dict] = Field(default_factory=list, max_length=6)
    significance_y_field: str | None = None
    p_adjust: str = Field(default="none", pattern=r"^(none|bonferroni|holm|fdr_bh)$")
    sig_style: str = Field(default="stars", pattern=r"^(stars|value)$")
    line_marker: bool = True
    point_size: float = Field(default=26, ge=1, le=800)
    point_alpha: float = Field(default=0.85, ge=0.05, le=1.0)
    heatmap_annotate: bool = True
    heatmap_cmap: str | None = None
    box_show_outliers: bool = True
    svg_text_as_path: bool = True
    positive_label: str | None = None

    # multi-panel layout
    panels: list[PanelSpec] = Field(default_factory=list)
    panel_layout: str = Field(default="auto", pattern=r"^(auto|1x2|1x3|2x2)$")
    panel_letters: bool = True
    share_axes: bool = False

    @model_validator(mode="after")
    def check(self):
        from app.schemas.visual_theme import validate_theme_config
        self.theme_overrides = validate_theme_config(self.theme_overrides)
        if self.chart_type not in CHART_TYPES:
            raise ValueError(f"chart_type 必须是 {CHART_TYPES} 之一")
        if round(self.width_in * self.dpi) * round(self.height_in * self.dpi) > MAX_RENDER_PIXELS:
            raise ValueError("输出总像素超过 4000 万，请减小尺寸或 DPI")
        for key, rng in (("x_range", self.x_range), ("y_range", self.y_range)):
            if rng is not None and (len(rng) != 2 or not all(math.isfinite(v) for v in rng) or rng[0] >= rng[1]):
                raise ValueError(f"{key} 必须是有限的 [min, max] 且 min < max")
        if self.chart_type == "multi":
            if not self.panels:
                raise ValueError("多面板图至少需要一个子图配置")
            if len(self.panels) > 4:
                raise ValueError("多面板图最多支持 4 个子图")
            capacity = {"1x2": 2, "1x3": 3, "2x2": 4}.get(self.panel_layout, 4)
            if len(self.panels) > capacity:
                raise ValueError(f"布局 {self.panel_layout} 最多支持 {capacity} 个子图")
            if self.share_axes:
                contracts = set()
                for panel in self.panels:
                    contracts.add((panel.chart_type, panel.x_field, tuple(panel.y_fields),
                                   self.x_label if panel.x_label is None else panel.x_label,
                                   self.y_label if panel.y_label is None else panel.y_label,
                                   tuple(self.x_range or []) if panel.x_range is None else tuple(panel.x_range),
                                   tuple(self.y_range or []) if panel.y_range is None else tuple(panel.y_range)))
                if len(contracts) > 1:
                    raise ValueError("共享坐标轴要求子图类型、X/Y字段、轴标签/单位与范围一致；不同单位请使用独立坐标轴")
            return self
        if self.chart_type in ("bar", "line", "scatter", "box", "violin", "errorbar", "roc", "pr", "confusion", "survival"):
            if not self.y_fields:
                raise ValueError("必须至少选择一个 Y 轴字段")
        if self.chart_type == "scatter" and not self.x_field:
            raise ValueError("散点图必须选择 X 轴字段")
        if self.chart_type == "scatter" and len(self.y_fields) != 1:
            raise ValueError("散点图只支持一个 Y 轴字段")
        if self.chart_type in ("roc", "pr") and (not self.x_field or len(self.y_fields) != 1):
            raise ValueError("ROC/PR 曲线需要选择「真值」字段与一个「预测分数」字段")
        if self.chart_type == "confusion" and (not self.x_field or len(self.y_fields) != 1):
            raise ValueError("混淆矩阵需要选择「真实标签」与「预测标签」字段")
        if self.chart_type == "survival" and (not self.x_field or len(self.y_fields) != 1):
            raise ValueError("生存曲线需要选择「时间」与「事件(0/1)」字段")
        if self.chart_type == "correlation" and len(self.y_fields) < 2:
            raise ValueError("相关性矩阵至少需要两个数值字段")
        if self.chart_type == "bar" and self.significance_pairs and self.significance_y_field and self.significance_y_field not in self.y_fields:
            raise ValueError("显著性检验字段必须属于选中的 Y 字段")
        for key, rng in (("x_range", self.x_range), ("y_range", self.y_range)):
            if rng is not None and (len(rng) != 2 or rng[0] >= rng[1]):
                raise ValueError(f"{key} 必须是 [min, max] 且 min < max")
        return self


# ---------------------------------------------------------------- theme / rc

def resolve_theme(theme_id: str, overrides: dict, custom_config: dict | None = None) -> dict:
    from app.schemas.visual_theme import validate_theme_config
    base = dict(DESIGN_SYSTEM)
    base.update(THEME_BY_ID.get(theme_id, THEME_BY_ID["nature"])["config"])
    if custom_config:
        base.update(validate_theme_config(custom_config))
    for k, v in validate_theme_config(overrides or {}).items():
        if v is not None and k in base:
            base[k] = v
    from matplotlib.colors import is_color_like
    if not isinstance(base.get("palette"), list) or not base["palette"] or not all(is_color_like(c) for c in base["palette"]):
        raise ValidationError("主题调色板必须包含有效颜色")
    for key in ("background", "grid_color", "text_color", "muted_color", "axis_color"):
        if not is_color_like(base.get(key)):
            raise ValidationError(f"主题颜色无效: {key}")
    return base


def _pick_font(preferred: str, warnings: list[str]) -> str:
    available = {f.name for f in font_manager.fontManager.ttflist}
    if preferred in available:
        return preferred
    for fallback in ("Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "WenQuanYi Zen Hei", "DejaVu Sans"):
        if fallback in available:
            if preferred not in ("DejaVu Sans",) and fallback != preferred:
                warnings.append(f"字体 {preferred} 不可用，已回退到 {fallback}")
            return fallback
    warnings.append(f"字体 {preferred} 不可用，使用 Matplotlib 默认字体，中文可能无法显示")
    return "DejaVu Sans"


def _rc(theme: dict, warnings: list[str]) -> dict:
    cn = _pick_font(theme.get("font_cn", "SimHei"), warnings)
    en = _pick_font(theme.get("font_en", "Arial"), warnings)
    return {
        "font.family": [en, cn],
        "font.sans-serif": [en, cn, "DejaVu Sans"],
        "axes.unicode_minus": False,
        "figure.facecolor": theme["background"],
        "savefig.facecolor": theme["background"],
        "axes.facecolor": theme["background"],
        "axes.edgecolor": theme["axis_color"],
        "axes.labelcolor": theme["text_color"],
        "axes.linewidth": theme["axis_width"],
        "axes.labelsize": theme["axis_size"],
        "axes.titlesize": theme["title_size"],
        "axes.titleweight": "normal",
        "xtick.color": theme["text_color"],
        "ytick.color": theme["text_color"],
        "xtick.labelsize": theme["tick_size"],
        "ytick.labelsize": theme["tick_size"],
        "xtick.direction": theme.get("tick_direction", "out"),
        "ytick.direction": theme.get("tick_direction", "out"),
        "xtick.major.size": theme["tick_length"],
        "ytick.major.size": theme["tick_length"],
        "xtick.major.width": theme["axis_width"],
        "ytick.major.width": theme["axis_width"],
        "legend.fontsize": theme["legend_size"],
        "legend.frameon": False,
        "lines.linewidth": theme["line_width"],
        "lines.markersize": theme["marker_size"],
        "axes.spines.top": theme.get("spines_top", False),
        "axes.spines.right": theme.get("spines_right", False),
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "figure.autolayout": False,
    }


# ---------------------------------------------------------------- data utils

def _numeric_series(df: pd.DataFrame, field: str | None, warnings: list[str]) -> pd.Series:
    if not field or field not in df.columns:
        raise ValidationError(f"数据中不存在字段: {field}")
    s = pd.to_numeric(df[field], errors="coerce").replace([np.inf, -np.inf], np.nan)
    bad = int(s.isna().sum() - df[field].isna().sum())
    if bad > 0:
        warnings.append(f"字段 {field} 有 {bad} 个非数值被转为缺失")
    missing = int(s.isna().sum())
    if missing:
        warnings.append(f"字段 {field} 存在 {missing} 个缺失或非有限值；不作为 0，按图型保留空缺或成对剔除")
    return s


def _x_categories(df, spec, warnings):
    if spec.x_field:
        if spec.x_field not in df.columns:
            raise ValidationError(f"数据中不存在字段: {spec.x_field}")
        return df[spec.x_field].fillna("缺失").astype(str)
    return pd.Series([str(i + 1) for i in range(len(df))], index=df.index)


def _pretty_rotation(n: int, rotation: float | None) -> float:
    if rotation is not None:
        return rotation
    return 0 if n <= 8 else 30


def _error_value(values: np.ndarray, kind: str) -> float:
    values = values[np.isfinite(values)]
    if values.size <= 1:
        return 0.0
    sd = float(np.std(values, ddof=1))
    if kind == "sem":
        return sd / np.sqrt(values.size)
    if kind == "ci95":
        from scipy.stats import t
        return float(t.ppf(0.975, values.size - 1)) * sd / np.sqrt(values.size)
    return sd


def _compact(value: float) -> str:
    if abs(value) >= 1000:
        return f"{value / 1000:.1f}k"
    if abs(value) >= 100:
        return f"{value:.0f}"
    return f"{value:.3g}"


def _contrast_text(cmap_name: str, norm: float, theme: dict) -> str:
    """Pick white/dark text from the actual rendered colormap luminance."""
    try:
        cmap = plt.get_cmap(cmap_name)
        r, g, b, _a = cmap(max(0.0, min(1.0, norm)))
        luminance = 0.299 * r + 0.587 * g + 0.114 * b
        return "white" if luminance < 0.52 else theme["text_color"]
    except Exception:
        return theme["text_color"]


def _format_tick(fmt: str):
    if not fmt or fmt.lower() == "auto":
        return None
    if fmt.startswith("%"):
        return FuncFormatter(lambda v, _pos: fmt % v)
    if "{" in fmt:
        return FuncFormatter(lambda v, _pos: fmt.format(v))
    return None


# ---------------------------------------------------------------- style helpers

def _apply_axes(ax, spec: ChartSpecModel, theme: dict, *, categorical_x: bool = False):
    axis_w = spec.axis_linewidth or theme["axis_width"]
    tick_len = spec.tick_length if spec.tick_length is not None else theme["tick_length"]
    tick_dir = spec.tick_direction or theme.get("tick_direction", "out")
    tick_size = spec.tick_label_size or theme["tick_size"]
    label_size = spec.axis_label_size or theme["axis_size"]
    ax.tick_params(axis="both", which="major", labelsize=tick_size, direction=tick_dir,
                   length=tick_len, width=axis_w, color=theme["axis_color"], labelcolor=theme["text_color"])
    ax.xaxis.label.set_size(label_size)
    ax.yaxis.label.set_size(label_size)
    ax.xaxis.label.set_color(theme["text_color"])
    ax.yaxis.label.set_color(theme["text_color"])

    for side, visible in (
        ("left", spec.show_left_spine),
        ("bottom", spec.show_bottom_spine),
        ("top", theme.get("spines_top", False) if spec.show_top_spine is None else spec.show_top_spine),
        ("right", theme.get("spines_right", False) if spec.show_right_spine is None else spec.show_right_spine),
    ):
        ax.spines[side].set_visible(visible)
        ax.spines[side].set_linewidth(axis_w)
        ax.spines[side].set_color(theme["axis_color"])

    if spec.grid_show and spec.grid_axis != "none" and spec.chart_type not in ("heatmap", "correlation", "confusion"):
        ax.grid(True, axis=spec.grid_axis, color=theme["grid_color"], linewidth=theme["grid_width"],
                linestyle="-", alpha=0.9)
        ax.set_axisbelow(True)
    else:
        ax.grid(False)

    if spec.x_range:
        ax.set_xlim(spec.x_range[0], spec.x_range[1])
    if spec.y_range:
        ax.set_ylim(spec.y_range[0], spec.y_range[1])
    xf = _format_tick(spec.x_format)
    yf = _format_tick(spec.y_format)
    if xf:
        ax.xaxis.set_major_formatter(xf)
    if yf:
        ax.yaxis.set_major_formatter(yf)

    if spec.x_label:
        ax.set_xlabel(spec.x_label)
    if spec.y_label:
        ax.set_ylabel(spec.y_label)


def _legend_args(spec: ChartSpecModel, theme: dict) -> dict:
    return {
        "frameon": spec.legend_frame,
        "markerscale": spec.legend_marker_scale,
        "labelspacing": spec.legend_labelspacing,
        "columnspacing": spec.legend_columnspacing,
        "fontsize": spec.legend_fontsize or theme["legend_size"],
        "title": spec.legend_title or None,
        "title_fontsize": (spec.legend_fontsize or theme["legend_size"]) + 0.5,
    }


def _apply_legend(fig, axes, spec: ChartSpecModel, theme: dict):
    if not spec.legend_show:
        return
    handles, labels = [], []
    for ax in axes:
        h, l = ax.get_legend_handles_labels()
        for handle, label in zip(h, l):
            if label and label not in labels:
                handles.append(handle)
                labels.append(label)
    if not handles:
        return
    kwargs = _legend_args(spec, theme)
    loc = (spec.legend_loc or theme.get("legend_loc", "best")).replace("_", " ")
    if loc in ("outside right", "right"):
        fig.legend(handles, labels, loc="outside right center",
                   ncol=spec.legend_ncol, **kwargs)
    elif loc in ("below", "outside bottom", "bottom"):
        fig.legend(handles, labels, loc="outside lower center",
                   ncol=max(spec.legend_ncol, min(4, len(labels))), **kwargs)
    elif loc in ("above", "outside top", "top"):
        fig.legend(handles, labels, loc="outside upper center",
                   ncol=max(spec.legend_ncol, min(4, len(labels))), **kwargs)
    elif loc in ("inside", "best"):
        if spec.chart_type in ("bar", "multi") and loc == "best":
            fig.legend(handles, labels, loc="outside upper center",
                       ncol=max(spec.legend_ncol, min(4, len(labels))), **kwargs)
        else:
            axes[0].legend(loc="best", ncol=spec.legend_ncol, **kwargs)
    else:
        try:
            axes[0].legend(loc=loc, ncol=spec.legend_ncol, **kwargs)
        except ValueError:
            axes[0].legend(loc="best", ncol=spec.legend_ncol, **kwargs)


# ---------------------------------------------------------------- drawing

def _series_color(theme, palette, identity, index=0):
    return theme.get("_series_colors", {}).get(str(identity), palette[index % len(palette)])

def _draw_bar(df, spec, ax, palette, theme, warnings):
    x = _x_categories(df, spec, warnings)
    ys = [_numeric_series(df, f, warnings) for f in spec.y_fields]
    work = pd.DataFrame({"__x__": x})
    for f, s in zip(spec.y_fields, ys):
        work[f] = s
    grouped = work.groupby("__x__", sort=False)[spec.y_fields]
    means = grouped.mean()
    labels = [str(v) for v in means.index.tolist()]
    n_series = len(spec.y_fields)
    xpos = np.arange(len(labels))
    counts = grouped.count()
    errors = None
    if spec.error_bars:
        errors = pd.DataFrame(index=means.index)
        for f in spec.y_fields:
            errs = []
            for label in means.index:
                vals = work.loc[work["__x__"] == label, f].dropna().values
                errs.append(_error_value(vals, spec.error_type))
            errors[f] = errs

    if spec.bar_mode == "stacked":
        bottom = np.zeros(len(labels))
        for i, f in enumerate(spec.y_fields):
            vals = means[f].values
            err = errors[f].values if errors is not None else None
            ax.bar(xpos, vals, bottom=bottom, label=f, color=_series_color(theme, palette, f, i),
                   width=0.62, edgecolor="white", linewidth=0.4, yerr=err,
                   capsize=2.5 if err is not None else 0)
            # A missing component makes the stack total unknown, never zero.
            bottom += vals
    else:
        width = 0.78 / n_series
        too_dense = (spec.bar_labels or spec.data_labels) and len(labels) * n_series > 16
        if too_dense:
            warnings.append("数据标签过密（柱数 > 16），已自动隐藏；请增大图表尺寸或减少系列")
        for i, f in enumerate(spec.y_fields):
            vals = means[f].values
            err = errors[f].values if errors is not None else None
            offset = (i - (n_series - 1) / 2) * width
            bars = ax.bar(xpos + offset, vals, width=width * 0.92, label=f,
                          color=_series_color(theme, palette, f, i), edgecolor="white", linewidth=0.4,
                          yerr=err, capsize=2.5 if err is not None else 0,
                          error_kw={"elinewidth": 0.9, "ecolor": theme["axis_color"], "capthick": 0.9})
            if (spec.bar_labels or spec.data_labels) and not too_dense:
                ax.bar_label(bars, labels=[_compact(v) if np.isfinite(v) else "" for v in vals],
                             fontsize=theme["annotation_size"], padding=2, color=theme["muted_color"])

    ax.set_xticks(xpos)
    rotation = _pretty_rotation(len(labels), spec.x_rotation)
    tick_labels = list(labels)
    if spec.show_n:
        n_values = counts[spec.y_fields[0]].astype(int).tolist()
        tick_labels = [f"{label}\n(n={n})" for label, n in zip(labels, n_values)]
    ax.set_xticklabels(tick_labels, rotation=rotation, ha="right" if rotation else "center")
    if not spec.x_label and spec.x_field:
        ax.set_xlabel(spec.x_field)
    if not spec.y_label and n_series == 1:
        ax.set_ylabel(spec.y_fields[0])

    if spec.significance_pairs and spec.y_fields:
        _draw_significance(ax, df, spec, x, labels, theme, warnings)


def _significance_results(df, spec, warnings):
    from scipy import stats
    from app.engines.visual.statistics import adjust_pvalues
    if not spec.significance_pairs:
        return []
    field = spec.significance_y_field or (spec.y_fields[0] if spec.y_fields else None)
    if field not in spec.y_fields:
        raise ValidationError("显著性检验字段必须属于当前柱图的 Y 字段")
    y = _numeric_series(df, field, warnings)
    x_series = _x_categories(df, spec, warnings)
    labels = list(dict.fromkeys(x_series))
    results = []
    for pair in spec.significance_pairs:
        g1 = str(pair.get("group1", ""))
        g2 = str(pair.get("group2", ""))
        if g1 not in labels or g2 not in labels:
            warnings.append(f"显著性分组不存在: {g1} / {g2}")
            continue
        a = y[x_series == g1].dropna().values
        b = y[x_series == g2].dropna().values
        if len(a) < 2 or len(b) < 2:
            warnings.append(f"显著性检验样本不足: {g1} vs {g2}")
            continue
        p = float(stats.ttest_ind(a, b, equal_var=False).pvalue)
        if not np.isfinite(p):
            warnings.append(f"显著性检验无法计算（常量或退化样本）: {g1} vs {g2}")
            continue
        results.append({"group1": g1, "group2": g2, "y_field": field, "n1": int(len(a)), "n2": int(len(b)),
                        "mean1": float(np.mean(a)), "mean2": float(np.mean(b)), "p_raw": p,
                        "test": "welch_t_two_sided", "p_adjust": spec.p_adjust,
                        "label_override": str(pair["label"]) if pair.get("label") else None})
    corrected = adjust_pvalues([result["p_raw"] for result in results], spec.p_adjust)
    for result, adjusted in zip(results, corrected):
        result["p_adjusted"] = float(adjusted)
    return results


def _draw_significance(ax, df, spec, x_series, labels, theme, warnings):
    results = _significance_results(df, spec, warnings)
    if not results:
        return
    top = ax.get_ylim()[1]
    span = max(ax.get_ylim()[1] - ax.get_ylim()[0], 1e-9)
    line_h = span * 0.045
    series_index = spec.y_fields.index(spec.significance_y_field or spec.y_fields[0])
    offset = (series_index - (len(spec.y_fields) - 1) / 2) * (0.78 / len(spec.y_fields)) if spec.bar_mode == "grouped" else 0
    for idx, result in enumerate(results):
        p = result["p_adjusted"]
        if spec.sig_style == "stars":
            label = "***" if p < 0.001 else "**" if p < 0.01 else "*" if p < 0.05 else "ns"
        else:
            label = f"p{'_adj' if spec.p_adjust != 'none' else ''}={p:.3g}"
        if result["label_override"]:
            label = result["label_override"]
        x1, x2 = labels.index(result["group1"]) + offset, labels.index(result["group2"]) + offset
        base_y = top + line_h * idx + span * 0.02
        ax.plot([x1, x1, x2, x2], [base_y, base_y + line_h, base_y + line_h, base_y],
                color=theme["axis_color"], linewidth=0.8, clip_on=False)
        ax.text((x1 + x2) / 2, base_y + line_h, label, ha="center", va="bottom",
                fontsize=theme["annotation_size"], color=theme["text_color"], clip_on=False)
    ax.set_ylim(top=top + line_h * (len(results) + 2))


def _draw_line(df, spec, ax, palette, theme, warnings):
    markers = ["o", "s", "^", "D", "v", "P", "X", "h"]
    categorical = False
    if spec.x_field:
        if spec.x_field not in df.columns:
            raise ValidationError(f"数据中不存在字段: {spec.x_field}")
        raw = df[spec.x_field]
        numeric = pd.to_numeric(raw, errors="coerce")
        if numeric.notna().all() and np.isfinite(numeric).all():
            order = np.argsort(numeric.values, kind="stable")
            xs = numeric.values[order]
        else:
            order = np.arange(len(df))
            labels = raw.fillna("缺失").astype(str).tolist()
            categories = list(dict.fromkeys(labels))
            lookup = {label: i for i, label in enumerate(categories)}
            xs = np.array([lookup[label] for label in labels])
            categorical = True
    else:
        order = np.arange(len(df))
        xs = np.arange(1, len(df) + 1)

    for i, f in enumerate(spec.y_fields):
        ys = _numeric_series(df, f, warnings).values[order]
        mask = ~np.isnan(ys.astype(float))
        # Keep NaN as a line break. All series share the same numeric X domain.
        ax.plot(xs, ys, label=f, color=_series_color(theme, palette, f, i),
                marker=markers[theme.get("_series_indices", {}).get(f, i) % len(markers)] if spec.line_marker else None,
                markersize=theme["marker_size"], linewidth=theme["line_width"],
                markeredgecolor=theme.get("marker_edge", "white"), markeredgewidth=0.5,
                solid_joinstyle="round")
        if spec.data_labels and mask.sum() <= 30:
            for xv, yv in zip(np.asarray(xs)[mask], ys[mask]):
                ax.annotate(f"{yv:.3g}", (xv, yv), textcoords="offset points", xytext=(0, 5),
                            ha="center", fontsize=theme["annotation_size"], color=theme["muted_color"])
    if categorical:
        n = len(categories)
        step = max(1, math.ceil(n / 12))
        ticks = list(range(0, n, step))
        ax.set_xticks(ticks)
        rotation = _pretty_rotation(len(ticks), spec.x_rotation)
        ax.set_xticklabels([categories[i] for i in ticks], rotation=rotation, ha="right" if rotation else "center")
    if not spec.x_label and spec.x_field:
        ax.set_xlabel(spec.x_field)
    if not spec.y_label and len(spec.y_fields) == 1:
        ax.set_ylabel(spec.y_fields[0])


def _draw_scatter(df, spec, ax, palette, theme, warnings):
    xs = _numeric_series(df, spec.x_field, warnings)
    ys = _numeric_series(df, spec.y_fields[0], warnings)
    if spec.group_field and spec.group_field in df.columns:
        groups = df[spec.group_field].fillna("缺失").astype(str)
        for i, (name, idx) in enumerate(groups.groupby(groups, sort=False).groups.items()):
            idx = list(idx)
            gx = xs.loc[idx].dropna()
            gy = ys.loc[idx].dropna()
            common = gx.index.intersection(gy.index)
            ax.scatter(gx.loc[common], gy.loc[common], s=spec.point_size, alpha=spec.point_alpha,
                       color=_series_color(theme, palette, name, i), label=str(name),
                       edgecolors=theme.get("marker_edge", "white"), linewidths=0.5)
    else:
        work = pd.DataFrame({"x": xs, "y": ys}).dropna()
        ax.scatter(work["x"], work["y"], s=spec.point_size, alpha=spec.point_alpha,
                   color=palette[0], edgecolors=theme.get("marker_edge", "white"), linewidths=0.5)
    if not spec.x_label:
        ax.set_xlabel(spec.x_field)
    if not spec.y_label:
        ax.set_ylabel(spec.y_fields[0])


def _grouped_series(df, spec, warnings):
    """Return ordered (labels, [value arrays]) for distribution plots."""
    if spec.group_field and spec.group_field in df.columns:
        y = _numeric_series(df, spec.y_fields[0], warnings)
        groups = df[spec.group_field].fillna("缺失").astype(str)
        labels, data = [], []
        for name, idx in groups.groupby(groups, sort=False).groups.items():
            vals = y.loc[list(idx)].dropna().values
            if len(vals):
                labels.append(str(name))
                data.append(vals)
        return labels, data
    labels, data = [], []
    for f in spec.y_fields:
        vals = _numeric_series(df, f, warnings).dropna().values
        if len(vals):
            labels.append(f)
            data.append(vals)
    return labels, data


def _draw_box(df, spec, ax, palette, theme, warnings):
    labels, data = _grouped_series(df, spec, warnings)
    if not data:
        raise ValidationError("没有可用于箱线图的有效数值数据")
    bp = ax.boxplot(
        data, tick_labels=labels, showfliers=spec.box_show_outliers, patch_artist=True, widths=0.52,
        medianprops={"color": theme["axis_color"], "linewidth": 1.4},
        whiskerprops={"color": theme["axis_color"], "linewidth": 0.9},
        capprops={"color": theme["axis_color"], "linewidth": 0.9},
        boxprops={"linewidth": 0.9},
        flierprops={"marker": "o", "markersize": 3.2, "markerfacecolor": theme["muted_color"],
                    "markeredgecolor": "none", "alpha": 0.55},
    )
    colors = [_series_color(theme, palette, label, i) for i, label in enumerate(labels)]
    for patch, color in zip(bp["boxes"], colors):
        patch.set_facecolor(color)
        patch.set_alpha(0.62)
        patch.set_edgecolor(theme["axis_color"])
    rotation = _pretty_rotation(len(labels), spec.x_rotation)
    ax.set_xticklabels(labels, rotation=rotation, ha="right" if rotation else "center")
    if not spec.y_label:
        ax.set_ylabel(spec.y_fields[0] if len(spec.y_fields) == 1 else "数值")
    for color, label in zip(colors, labels):
        ax.add_line(Line2D([], [], color=color, linewidth=6, alpha=0.62, label=label))


def _draw_violin(df, spec, ax, palette, theme, warnings):
    labels, data = _grouped_series(df, spec, warnings)
    if not data:
        raise ValidationError("没有可用于小提琴图的有效数值数据")
    positions = np.arange(1, len(data) + 1)
    parts = ax.violinplot(data, positions=positions, widths=0.72, showmeans=False,
                          showmedians=True, showextrema=False)
    for i, body in enumerate(parts["bodies"]):
        body.set_facecolor(_series_color(theme, palette, labels[i], i))
        body.set_edgecolor(theme["axis_color"])
        body.set_alpha(0.55)
        body.set_linewidth(0.8)
    if "cmedians" in parts:
        parts["cmedians"].set_color(theme["axis_color"])
        parts["cmedians"].set_linewidth(1.2)
    for pos, vals in zip(positions, data):
        q1, q3 = np.percentile(vals, [25, 75])
        ax.vlines(pos, q1, q3, color=theme["axis_color"], linewidth=3.5, alpha=0.85)
    ax.set_xticks(positions)
    rotation = _pretty_rotation(len(labels), spec.x_rotation)
    ax.set_xticklabels(labels, rotation=rotation, ha="right" if rotation else "center")
    if not spec.y_label:
        ax.set_ylabel(spec.y_fields[0] if len(spec.y_fields) == 1 else "数值")
    for i, label in enumerate(labels):
        color = _series_color(theme, palette, label, i)
        ax.add_line(Line2D([], [], color=color, linewidth=6, alpha=0.55, label=label))


def _draw_errorbar(df, spec, ax, palette, theme, warnings):
    x = _x_categories(df, spec, warnings)
    n_series = len(spec.y_fields)
    labels = list(dict.fromkeys(x.tolist()))
    xpos = np.arange(len(labels))
    width = 0.5 / max(n_series, 1)
    for i, f in enumerate(spec.y_fields):
        y = _numeric_series(df, f, warnings)
        means, errs = [], []
        for label in labels:
            vals = y[x == label].dropna().values
            means.append(float(np.mean(vals)) if len(vals) else np.nan)
            errs.append(_error_value(vals, spec.error_type))
        offset = (i - (n_series - 1) / 2) * width
        ax.errorbar(xpos + offset, means, yerr=errs, fmt="o", color=_series_color(theme, palette, f, i),
                    markersize=theme["marker_size"], capsize=3, elinewidth=1.0,
                    markeredgecolor="white", markeredgewidth=0.5, label=f)
        if spec.data_labels:
            for xv, yv in zip(xpos + offset, means):
                if not np.isnan(yv):
                    ax.annotate(f"{yv:.3g}", (xv, yv), textcoords="offset points", xytext=(0, 7),
                                ha="center", fontsize=theme["annotation_size"], color=theme["muted_color"])
    ax.set_xticks(xpos)
    rotation = _pretty_rotation(len(labels), spec.x_rotation)
    ax.set_xticklabels(labels, rotation=rotation, ha="right" if rotation else "center")
    if not spec.x_label and spec.x_field:
        ax.set_xlabel(spec.x_field)
    if not spec.y_label and n_series == 1:
        ax.set_ylabel(spec.y_fields[0])


def _draw_heatmap(df, spec, fig, ax, palette, theme, warnings):
    cols = spec.y_fields or df.select_dtypes(include=[np.number]).columns.tolist()
    if not cols:
        raise ValidationError("热力图需要至少一个数值字段")
    for c in cols:
        if c not in df.columns:
            raise ValidationError(f"数据中不存在字段: {c}")
    matrix = df[cols].apply(pd.to_numeric, errors="coerce").replace([np.inf, -np.inf], np.nan)
    if matrix.size > 40_000:
        raise ValidationError("热力图最多支持 40000 个单元格，请聚合数据")
    if not matrix.notna().any().any():
        raise ValidationError("热力图没有有效数值")
    missing = int(matrix.isna().sum().sum())
    if missing:
        warnings.append(f"热力图数据含 {missing} 个缺失值，显示为空白")
    values = matrix.values.astype(float)
    cmap = spec.heatmap_cmap or theme.get("heatmap_cmap", "Blues")
    im = ax.pcolormesh(np.arange(values.shape[1] + 1) - .5,
                       np.arange(values.shape[0] + 1) - .5,
                       np.ma.masked_invalid(values), cmap=cmap, shading="flat", rasterized=False)
    ax.set_ylim(values.shape[0] - .5, -.5)
    ax.set_xlim(-.5, values.shape[1] - .5)
    ax.set_xticks(np.arange(len(cols)))
    rotation = spec.x_rotation if spec.x_rotation is not None else 30
    ax.set_xticklabels(cols, rotation=rotation, ha="right" if rotation else "center")
    if spec.x_field and spec.x_field in df.columns:
        row_labels = df[spec.x_field].astype(str).tolist()
        ax.set_yticks(np.arange(len(row_labels)))
        ax.set_yticklabels(row_labels)
    else:
        ax.set_yticks(np.arange(values.shape[0]))
        ax.set_yticklabels([str(i + 1) for i in range(values.shape[0])])
    if spec.heatmap_annotate and values.size <= 400:
        vmin, vmax = np.nanmin(values), np.nanmax(values)
        for i in range(values.shape[0]):
            for j in range(values.shape[1]):
                v = values[i, j]
                if np.isnan(v):
                    continue
                norm = (v - vmin) / (vmax - vmin) if vmax > vmin else 0.5
                ax.text(j, i, f"{v:.3g}", ha="center", va="center",
                        color=_contrast_text(cmap, norm, theme),
                        fontsize=theme["annotation_size"])
    cbar = fig.colorbar(im, ax=ax, shrink=0.82, pad=0.02)
    cbar.solids.set_rasterized(False)
    cbar.ax.tick_params(labelsize=theme["tick_size"], width=0.6, length=2.5)
    cbar.outline.set_linewidth(0.6)
    cbar.outline.set_edgecolor(theme["axis_color"])


def _draw_correlation(df, spec, fig, ax, palette, theme, warnings):
    cols = []
    for c in spec.y_fields:
        if c not in df.columns:
            raise ValidationError(f"数据中不存在字段: {c}")
        if pd.to_numeric(df[c], errors="coerce").notna().sum() >= 2:
            cols.append(c)
    if len(cols) < 2:
        raise ValidationError("相关性矩阵至少需要两个含有效数值的字段")
    matrix = df[cols].apply(pd.to_numeric, errors="coerce").replace([np.inf, -np.inf], np.nan).corr().values
    if not np.isfinite(matrix).any():
        raise ValidationError("相关性无法计算：数值列为常量或有效配对不足")
    cmap = spec.heatmap_cmap or "RdBu_r"
    im = ax.pcolormesh(np.arange(len(cols) + 1) - .5, np.arange(len(cols) + 1) - .5,
                       np.ma.masked_invalid(matrix), cmap=cmap, vmin=-1, vmax=1,
                       shading="flat", rasterized=False)
    ax.set_ylim(len(cols) - .5, -.5)
    ax.set_xlim(-.5, len(cols) - .5)
    ax.set_aspect("equal")
    ax.set_xticks(np.arange(len(cols)))
    ax.set_yticks(np.arange(len(cols)))
    rotation = spec.x_rotation if spec.x_rotation is not None else 35
    ax.set_xticklabels(cols, rotation=rotation, ha="right" if rotation else "center")
    ax.set_yticklabels(cols)
    if spec.heatmap_annotate:
        for i in range(len(cols)):
            for j in range(len(cols)):
                v = matrix[i, j]
                if not np.isfinite(v):
                    continue
                ax.text(j, i, f"{v:.2f}", ha="center", va="center",
                        color=_contrast_text(cmap, (v + 1) / 2, theme),
                        fontsize=theme["annotation_size"])
    cbar = fig.colorbar(im, ax=ax, shrink=0.82, pad=0.02)
    cbar.solids.set_rasterized(False)
    cbar.set_label("Pearson r", fontsize=theme["annotation_size"])
    cbar.ax.tick_params(labelsize=theme["tick_size"], width=0.6, length=2.5)
    cbar.outline.set_linewidth(0.6)
    cbar.outline.set_edgecolor(theme["axis_color"])


def _binary_labels(series: pd.Series, positive_label: str | None = None) -> np.ndarray:
    if series.isna().any():
        raise ValidationError("二分类标签含缺失值，请先成对剔除")
    numeric = pd.to_numeric(series, errors="coerce")
    if numeric.notna().all() and set(np.unique(numeric.dropna())) <= {0, 1, 0.0, 1.0}:
        if len(np.unique(numeric)) != 2:
            raise ValidationError("二分类字段必须同时包含正类与负类")
        if positive_label not in (None, "0", "1", "0.0", "1.0"):
            raise ValidationError("正类标签不在二分类字段中")
        if positive_label in ("0", "0.0"):
            return 1 - numeric.values.astype(int)
        return numeric.values.astype(int)
    labels = sorted(series.astype(str).unique())
    if len(labels) != 2:
        raise ValidationError("二分类字段必须包含且仅包含两类")
    if positive_label is None:
        raise ValidationError("文本二分类标签必须显式指定 positive_label（正类标签）")
    if positive_label not in labels:
        raise ValidationError("正类标签不在二分类字段中")
    return (series.astype(str) == positive_label).values.astype(int)


def _classification_counts(y_true, score):
    """Threshold-grouped cumulative counts; ties are never split."""
    y = np.asarray(y_true)
    scores = np.asarray(score, dtype=float)
    if y.ndim != 1 or scores.ndim != 1 or len(y) != len(scores) or not len(y):
        raise ValidationError("真值与预测分数必须为长度一致的非空向量")
    if not np.isfinite(scores).all() or not np.isfinite(y.astype(float)).all():
        raise ValidationError("分类评估含非有限值，请先成对剔除")
    if set(np.unique(y)) != {0, 1}:
        raise ValidationError("每个分类评估组必须同时包含正类与负类")
    order = np.argsort(-scores, kind="stable")
    y, scores = y[order], scores[order]
    end = np.r_[np.flatnonzero(np.diff(scores)), len(scores) - 1]
    tp = np.cumsum(y == 1)[end]
    fp = end + 1 - tp
    return tp, fp, int((y == 1).sum()), int((y == 0).sum())


def _roc_points(y_true: np.ndarray, score: np.ndarray):
    tp, fp, positives, negatives = _classification_counts(y_true, score)
    fpr, tpr = np.r_[0., fp / negatives], np.r_[0., tp / positives]
    trapezoid = getattr(np, "trapezoid", None) or np.trapz
    auc = float(trapezoid(tpr, fpr))
    return np.array(fpr), np.array(tpr), auc


def _pr_points(y_true: np.ndarray, score: np.ndarray):
    tp, fp, positives, _negatives = _classification_counts(y_true, score)
    recall, precision = tp / positives, tp / (tp + fp)
    ap = float(np.sum(np.diff(np.r_[0., recall]) * precision))
    # Reverse threshold order to draw conventional precision(recall). Keep ties
    # in threshold order rather than sorting equal-recall points independently.
    r, p = np.r_[recall[::-1], 0.], np.r_[precision[::-1], 1.]
    return r, p, ap


def _classification_groups(df, spec, warnings):
    if spec.x_field not in df.columns:
        raise ValidationError(f"数据中不存在字段: {spec.x_field}")
    scores = _numeric_series(df, spec.y_fields[0], warnings)
    valid = df[spec.x_field].notna() & scores.notna()
    if spec.group_field:
        if spec.group_field not in df.columns:
            raise ValidationError(f"数据中不存在字段: {spec.group_field}")
        valid &= df[spec.group_field].notna()
    dropped = int((~valid).sum())
    if dropped:
        warnings.append(f"分类评估已成对剔除 {dropped} 行缺失真值/分数/分组；有效 N={int(valid.sum())}")
    work = df.loc[valid].copy()
    work[spec.y_fields[0]] = scores.loc[valid]
    if work.empty:
        raise ValidationError("分类评估没有有效配对数据")
    iterable = work.groupby(spec.group_field, sort=False) if spec.group_field else [(None, work)]
    for name, part in iterable:
        try:
            truth = _binary_labels(part[spec.x_field], spec.positive_label)
        except ValidationError as exc:
            raise ValidationError(f"分组 {name if name is not None else '全部数据'}: {exc}") from exc
        yield name, truth, part[spec.y_fields[0]].to_numpy(dtype=float)


def _draw_roc(df, spec, ax, palette, theme, warnings):
    for i, (name, truth, score) in enumerate(_classification_groups(df, spec, warnings)):
        fpr, tpr, auc = _roc_points(truth, score)
        label = f"{name} (AUC={auc:.3f}, N={len(truth)})" if name is not None else f"AUC={auc:.3f} (N={len(truth)})"
        ax.plot(fpr, tpr, color=_series_color(theme, palette, name, i), linewidth=theme["line_width"], label=label)
    ax.plot([0, 1], [0, 1], linestyle=(0, (3, 3)), color=theme["muted_color"], linewidth=0.9)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1.02)
    ax.set_xlabel(spec.x_label or "False Positive Rate")
    ax.set_ylabel(spec.y_label or "True Positive Rate")
    ax.set_aspect("equal")


def _draw_pr(df, spec, ax, palette, theme, warnings):
    for i, (name, truth, score) in enumerate(_classification_groups(df, spec, warnings)):
        r, p, ap = _pr_points(truth, score)
        label = f"{name} (AP={ap:.3f}, N={len(truth)})" if name is not None else f"AP={ap:.3f} (N={len(truth)})"
        ax.step(r, p, where="post", color=_series_color(theme, palette, name, i), linewidth=theme["line_width"], label=label)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1.02)
    ax.set_xlabel(spec.x_label or "Recall")
    ax.set_ylabel(spec.y_label or "Precision")


def _draw_confusion(df, spec, fig, ax, palette, theme, warnings):
    if spec.x_field not in df.columns or spec.y_fields[0] not in df.columns:
        raise ValidationError("混淆矩阵字段不存在")
    valid = df[[spec.x_field, spec.y_fields[0]]].notna().all(axis=1)
    if not valid.all():
        warnings.append(f"混淆矩阵已成对剔除 {int((~valid).sum())} 行缺失标签")
    truth = df.loc[valid, spec.x_field].astype(str)
    pred = df.loc[valid, spec.y_fields[0]].astype(str)
    categories = sorted(set(truth.dropna().unique()) | set(pred.dropna().unique()))
    if not categories:
        raise ValidationError("混淆矩阵没有可用标签")
    index = {c: i for i, c in enumerate(categories)}
    matrix = np.zeros((len(categories), len(categories)), dtype=int)
    for t, p in zip(truth, pred):
        if t in index and p in index:
            matrix[index[t], index[p]] += 1
    im = ax.pcolormesh(np.arange(len(categories) + 1) - .5, np.arange(len(categories) + 1) - .5,
                       matrix, cmap=spec.heatmap_cmap or "Blues", shading="flat", rasterized=False)
    ax.set_ylim(len(categories) - .5, -.5)
    ax.set_xlim(-.5, len(categories) - .5)
    ax.set_aspect("equal")
    ax.set_xticks(np.arange(len(categories)))
    ax.set_yticks(np.arange(len(categories)))
    ax.set_xticklabels(categories, rotation=35, ha="right")
    ax.set_yticklabels(categories)
    ax.set_xlabel(spec.x_label or "预测类别")
    ax.set_ylabel(spec.y_label or "真实类别")
    vmax = matrix.max() if matrix.size else 0
    for i in range(len(categories)):
        for j in range(len(categories)):
            v = matrix[i, j]
            ax.text(j, i, str(v), ha="center", va="center",
                    color=_contrast_text(spec.heatmap_cmap or "Blues", (v / vmax) if vmax else 0, theme),
                    fontsize=theme["annotation_size"] + 0.5)
    cbar = fig.colorbar(im, ax=ax, shrink=0.82, pad=0.02)
    cbar.solids.set_rasterized(False)
    cbar.ax.tick_params(labelsize=theme["tick_size"], width=0.6, length=2.5)
    cbar.outline.set_linewidth(0.6)
    cbar.outline.set_edgecolor(theme["axis_color"])


def _km_estimate(time: np.ndarray, event: np.ndarray):
    order = np.argsort(time)
    t = time[order]
    e = event[order].astype(int)
    unique_times = np.unique(t)
    survival = []
    s = 1.0
    at_risk = len(t)
    for ut in unique_times:
        deaths = int(((t == ut) & (e == 1)).sum())
        censored = int(((t == ut) & (e == 0)).sum())
        if at_risk > 0 and deaths:
            s *= 1.0 - deaths / at_risk
        survival.append(s)
        at_risk -= deaths + censored
    censored_points = []
    for ut in unique_times:
        if ((t == ut) & (e == 0)).any():
            idx = int(np.searchsorted(unique_times, ut))
            censored_points.append((ut, survival[idx]))
    return unique_times, np.array(survival), censored_points


def _draw_survival(df, spec, ax, palette, theme, warnings):
    time = _numeric_series(df, spec.x_field, warnings)
    event = _numeric_series(df, spec.y_fields[0], warnings)
    if event.isna().any() or not set(event.unique()) <= {0, 1}:
        raise ValidationError("生存曲线的「事件」字段必须为 0/1")
    if time.isna().any() or (time < 0).any():
        raise ValidationError("生存曲线时间必须为非缺失的有限非负数")
    multi = bool(spec.group_field and spec.group_field in df.columns)
    if multi:
        if df[spec.group_field].isna().any():
            raise ValidationError("生存曲线分组不能缺失")
        groups = df[spec.group_field].astype(str)
        iterable = groups.groupby(groups, sort=False).groups.items()
    else:
        iterable = [("Overall", df.index)]
    for i, (name, idx) in enumerate(iterable):
        idx = list(idx)
        t = time.loc[idx].dropna()
        e = event.loc[idx]
        common = t.index.intersection(e.index)
        times, surv, censored = _km_estimate(t.loc[common].values, e.loc[common].values)
        ax.step(np.r_[0., times], np.r_[1., surv], where="post", color=_series_color(theme, palette, name, i),
                linewidth=theme["line_width"], label=str(name) if multi else "Kaplan–Meier")
        if censored:
            cx = [p[0] for p in censored]
            cy = [p[1] for p in censored]
            ax.plot(cx, cy, linestyle="none", marker="+", markersize=4.5,
                    color=_series_color(theme, palette, name, i), markeredgewidth=0.9)
    ax.set_ylim(0, 1.04)
    ax.set_xlabel(spec.x_label or "时间")
    ax.set_ylabel(spec.y_label or "生存概率 S(t)")


# ---------------------------------------------------------------- figure build

def _apply_title(ax, spec, theme):
    if spec.title and spec.chart_type != "multi":
        ax.set_title(spec.title, pad=8, fontsize=spec.title_size or theme["title_size"])


def _effective_panel_spec(panel: PanelSpec, base: ChartSpecModel):
    spec = base.model_copy(deep=True)
    spec.chart_type = panel.chart_type
    spec.x_field = panel.x_field
    spec.y_fields = list(panel.y_fields)
    spec.group_field = panel.group_field
    for key in ("x_label", "y_label", "legend_show"):
        if getattr(panel, key) is not None:
            setattr(spec, key, getattr(panel, key))
    for key in ("x_range", "y_range"):
        if getattr(panel, key) is not None:
            setattr(spec, key, getattr(panel, key) or None)
    return spec


def _draw_panel(df, panel: PanelSpec, base: ChartSpecModel, fig, ax, theme, warnings):
    spec = _effective_panel_spec(panel, base)
    palette = theme["palette"]
    if panel.chart_type == "bar":
        _draw_bar(df, spec, ax, palette, theme, warnings)
    elif panel.chart_type == "line":
        _draw_line(df, spec, ax, palette, theme, warnings)
    elif panel.chart_type == "scatter":
        _draw_scatter(df, spec, ax, palette, theme, warnings)
    elif panel.chart_type == "box":
        _draw_box(df, spec, ax, palette, theme, warnings)
    elif panel.chart_type == "violin":
        _draw_violin(df, spec, ax, palette, theme, warnings)
    elif panel.chart_type == "errorbar":
        _draw_errorbar(df, spec, ax, palette, theme, warnings)
    elif panel.chart_type == "heatmap":
        _draw_heatmap(df, spec, fig, ax, palette, theme, warnings)
    elif panel.chart_type == "correlation":
        _draw_correlation(df, spec, fig, ax, palette, theme, warnings)
    _apply_axes(ax, spec, theme, categorical_x=panel.chart_type in ("bar", "box", "violin", "errorbar"))
    title = panel.title
    if base.panel_letters and title:
        title = re.sub(r"^[A-Z][.、:：]\s*", "", title)
    if title:
        ax.set_title(title, pad=5, fontsize=base.title_size or theme["title_size"])


def _grid_shape(layout: str, count: int):
    if layout == "1x2":
        return 1, 2
    if layout == "1x3":
        return 1, 3
    if layout == "2x2":
        return 2, 2
    if count <= 1:
        return 1, 1
    if count <= 2:
        return 1, 2
    if count == 3:
        return 1, 3
    return 2, 2


LETTERS = "ABCDEFGH"


def _panel_dataframes(df, spec, panel_frames):
    if spec.chart_type != "multi":
        return [df]
    if panel_frames is None:
        if any(p.source_file_id or (p.source_sheet and p.source_sheet != spec.source_sheet) for p in spec.panels):
            raise ValidationError("含独立来源的多面板渲染必须提供已授权的 panel_frames")
        return [df] * len(spec.panels)
    if len(panel_frames) != len(spec.panels) or not all(isinstance(frame, pd.DataFrame) for frame in panel_frames):
        raise ValidationError("panel_frames 必须与子图数量一一对应")
    return list(panel_frames)


def _validate_shared_domains(spec, frames):
    if spec.chart_type != "multi" or not spec.share_axes:
        return
    domains = []
    for panel, frame in zip(spec.panels, frames):
        # Numerical axes may legitimately have different data extents. Category
        # axes, however, must encode an identical ordered domain before sharing.
        if panel.chart_type == "correlation":
            domains.append(("correlation", tuple(panel.y_fields)))
        elif panel.x_field and panel.x_field in frame:
            raw = frame[panel.x_field]
            numeric = pd.to_numeric(raw, errors="coerce")
            continuous = panel.chart_type in ("line", "scatter") and numeric.notna().all() and np.isfinite(numeric).all()
            domains.append(("numeric",) if continuous else ("categories", tuple(dict.fromkeys(raw.fillna("缺失").astype(str)))))
        elif panel.chart_type in ("box", "violin"):
            labels = tuple(frame[panel.group_field].dropna().astype(str).unique()) if panel.group_field else tuple(panel.y_fields)
            domains.append(("distributions", labels))
        elif panel.chart_type == "heatmap":
            domains.append(("matrix", len(frame), tuple(panel.y_fields)))
        else:
            domains.append(("index",) if panel.chart_type in ("line", "scatter") else ("categories", len(frame)))
    if len(set(domains)) > 1:
        raise ValidationError("共享坐标轴的分类顺序/域不一致，请统一分类或使用独立坐标轴")


def _build_figure(df, spec: ChartSpecModel, theme: dict, warnings: list[str], *, panel_frames=None):
    frames = _panel_dataframes(df, spec, panel_frames)
    panels = spec.panels if spec.chart_type == "multi" else [spec]
    for index, (panel, frame) in enumerate(zip(panels, frames)):
        prefix = f"子图 {LETTERS[index]} " if spec.chart_type == "multi" else ""
        if len(frame) > MAX_DATA_ROWS:
            raise ValidationError(prefix + "绘图数据超过 100000 行，请先筛选或聚合")
        if frame.empty:
            raise ValidationError(prefix + "绘图数据为空")
        for field in [panel.x_field, *panel.y_fields, panel.group_field]:
            if field and field not in frame:
                raise ValidationError(prefix + f"数据中不存在字段: {field}")
    _validate_shared_domains(spec, frames)
    fig = plt.figure(figsize=(spec.width_in, spec.height_in), layout="constrained")
    try:
        return _populate_figure(fig, df, spec, theme, warnings, frames)
    except Exception:
        plt.close(fig)
        raise


def _populate_figure(fig, df, spec, theme, warnings, frames):
    identities = []
    panels = spec.panels if spec.chart_type == "multi" else [spec]
    for panel, frame in zip(panels, frames):
        if panel.group_field:
            if panel.group_field not in frame.columns:
                raise ValidationError(f"数据中不存在字段: {panel.group_field}")
            identities.extend(frame[panel.group_field].dropna().astype(str).unique())
        else:
            identities.extend(panel.y_fields)
    identities = list(dict.fromkeys(identities))
    theme = {**theme,
             "_series_colors": {name: theme["palette"][i % len(theme["palette"])] for i, name in enumerate(identities)},
             "_series_indices": {name: i for i, name in enumerate(identities)}}
    palette = theme["palette"]

    if spec.chart_type == "multi":
        rows, cols = _grid_shape(spec.panel_layout, len(spec.panels))
        axes = fig.subplots(rows, cols, squeeze=False, sharex=spec.share_axes, sharey=spec.share_axes)
        flat = axes.flatten()
        for idx, panel in enumerate(spec.panels):
            ax = flat[idx]
            _draw_panel(frames[idx], panel, spec, fig, ax, theme, warnings)
            if spec.panel_letters:
                ax.text(-0.10, 1.04, LETTERS[idx], transform=ax.transAxes,
                        fontsize=(spec.title_size or theme["title_size"]) + 2.5,
                        fontweight="bold", family="DejaVu Sans", va="bottom", ha="left", color=theme["text_color"])
        for idx in range(len(spec.panels), len(flat)):
            flat[idx].set_visible(False)
        if spec.title:
            fig.suptitle(spec.title, fontsize=(spec.title_size or theme["title_size"]) + 1.5)
        _apply_legend(fig, [flat[i] for i, panel in enumerate(spec.panels) if panel.legend_show is not False], spec, theme)
        return fig, list(flat[: len(spec.panels)])

    ax = fig.add_subplot(111)
    ct = spec.chart_type
    if ct == "bar":
        _draw_bar(df, spec, ax, palette, theme, warnings)
    elif ct == "line":
        _draw_line(df, spec, ax, palette, theme, warnings)
    elif ct == "scatter":
        _draw_scatter(df, spec, ax, palette, theme, warnings)
    elif ct == "box":
        _draw_box(df, spec, ax, palette, theme, warnings)
    elif ct == "violin":
        _draw_violin(df, spec, ax, palette, theme, warnings)
    elif ct == "errorbar":
        _draw_errorbar(df, spec, ax, palette, theme, warnings)
    elif ct == "heatmap":
        _draw_heatmap(df, spec, fig, ax, palette, theme, warnings)
    elif ct == "correlation":
        _draw_correlation(df, spec, fig, ax, palette, theme, warnings)
    elif ct == "roc":
        _draw_roc(df, spec, ax, palette, theme, warnings)
    elif ct == "pr":
        _draw_pr(df, spec, ax, palette, theme, warnings)
    elif ct == "confusion":
        _draw_confusion(df, spec, fig, ax, palette, theme, warnings)
    elif ct == "survival":
        _draw_survival(df, spec, ax, palette, theme, warnings)

    _apply_axes(ax, spec, theme, categorical_x=ct in ("bar", "box", "violin", "errorbar", "confusion", "survival"))
    _apply_title(ax, spec, theme)
    _apply_legend(fig, [ax], spec, theme)
    return fig, [ax]


def render_chart(df: pd.DataFrame, spec: ChartSpecModel, custom_theme_config: dict | None = None, *, panel_frames=None) -> tuple[dict[str, bytes], list[str]]:
    warnings: list[str] = []
    theme = resolve_theme(spec.theme_id, spec.theme_overrides, custom_theme_config)
    rc = _rc(theme, warnings)
    rc["svg.fonttype"] = "path" if spec.svg_text_as_path else "none"
    with plt.rc_context(rc):
        fig, _axes = _build_figure(df, spec, theme, warnings, panel_frames=panel_frames)
        try:
            outputs: dict[str, bytes] = {}
            for fmt in FIGURE_FORMATS:
                buf = io.BytesIO()
                kwargs = {"format": fmt, "bbox_inches": None, "facecolor": theme["background"]}
                if fmt in ("png", "tiff"):
                    kwargs["dpi"] = spec.dpi
                if fmt == "tiff":
                    kwargs["pil_kwargs"] = {"compression": "tiff_lzw"}
                with pywarnings.catch_warnings(record=True) as captured:
                    pywarnings.simplefilter("always")
                    fig.savefig(buf, **kwargs)
                for warning in captured:
                    if "constrained_layout not applied" in str(warning.message):
                        raise ValidationError("图表尺寸不足以容纳文字与图例，请增大尺寸或减小字号/系列数")
                outputs[fmt] = buf.getvalue()
        finally:
            plt.close(fig)
    return outputs, list(dict.fromkeys(warnings))


def generate_chart(df: pd.DataFrame, spec: ChartSpecModel, custom_theme_config: dict | None = None) -> tuple[bytes, bytes, list[str]]:
    """Backward-compatible helper returning (svg, png, warnings)."""
    outputs, warnings = render_chart(df, spec, custom_theme_config)
    return outputs["svg"], outputs["png"], warnings


def _frame_render_metadata(df, spec):
    fields = list(dict.fromkeys(f for f in [spec.x_field, *spec.y_fields, spec.group_field] if f in df.columns))
    if spec.chart_type == "heatmap" and not spec.y_fields:
        fields = list(dict.fromkeys([*fields, *df.select_dtypes(include=[np.number]).columns]))
    clean = df[fields].replace([np.inf, -np.inf], np.nan).copy() if fields else df.copy()
    numeric_fields = set(spec.y_fields) if spec.chart_type != "confusion" else set()
    if spec.chart_type in ("scatter", "survival"):
        numeric_fields.add(spec.x_field)
    for field in numeric_fields:
        if field in clean:
            clean[field] = pd.to_numeric(clean[field], errors="coerce").replace([np.inf, -np.inf], np.nan)
    return {
        "source_rows": int(len(df)),
        "valid_rows": int(clean.dropna().shape[0]),
        "valid_rows_definition": "complete rows across mapped fields after numeric coercion/nonfinite removal; not zero imputation",
        "mapped_fields": fields,
        "valid_values_by_field": {field: int(clean[field].notna().sum()) for field in fields},
    }


def generate_chart_job(db, job) -> dict:
    from app.api.v1.files import register_file
    from app.infrastructure.storage import local as storage
    from app.infrastructure.storage.batch import record_output
    from app.models import ChartSpec, File, User, VisualTheme, Job, utcnow

    from app.engines.data.profile import list_sheets, load_dataframe

    data_in = job.input_data or {}
    lease_started_at = (data_in.get("_worker_lease") or {}).get("started_at")
    if job.job_type == "chart_generate":
        from sqlalchemy import select
        if db.scalar(select(Job.status).where(Job.id == job.id)) != "RUNNING":
            raise ValidationError("图表任务已过期或中断，禁止发布产物")
    file = db.get(File, data_in.get("source_file_id"))
    if not file:
        raise ValueError("数据源文件不存在")
    user = db.get(User, job.user_id)
    if not user or file.owner_id != user.id:
        raise ValueError("无权使用该数据源")
    spec = ChartSpecModel.model_validate(data_in.get("spec") or {})
    source_cache = {}

    def source_frame(source, sheet, label):
        if source is None:
            raise ValidationError(f"{label}数据源文件不存在")
        if source.owner_id != user.id:
            raise ValidationError(f"{label}无权使用该数据源")
        ext = "." + source.original_name.rsplit(".", 1)[-1].lower()
        if ext not in (".csv", ".xlsx"):
            raise ValidationError(f"{label}数据源仅支持 CSV / XLSX")
        key = (source.id, sheet)
        if key not in source_cache:
            raw = storage.read_bytes(source.storage_key)
            sheets = list_sheets(raw) if ext == ".xlsx" else []
            if sheet and (not sheets or sheet not in sheets):
                raise ValidationError(f"{label}工作表不存在: {sheet}")
            resolved = sheet or (sheets[0] if sheets else None)
            source_cache[key] = (load_dataframe(raw, ext, resolved), resolved)
        return source_cache[key]

    df, resolved_main_sheet = source_frame(file, spec.source_sheet, "主图 ")
    panel_frames, panel_sources = [], []
    if spec.chart_type == "multi":
        for index, panel in enumerate(spec.panels):
            source = db.get(File, panel.source_file_id) if panel.source_file_id else file
            sheet = panel.source_sheet if panel.source_sheet is not None else (None if panel.source_file_id else resolved_main_sheet)
            frame, resolved_sheet = source_frame(source, sheet, f"子图 {LETTERS[index]} ")
            panel_frames.append(frame)
            panel_sources.append({"source_file_id": source.id, "source_sha256": source.sha256, "source_sheet": resolved_sheet})

    custom_theme = None
    theme_row = db.get(VisualTheme, spec.theme_id)
    if theme_row and not theme_row.is_builtin:
        if theme_row.owner_id != user.id:
            raise ValueError("无权使用该主题")
        custom_theme = theme_row.theme_config

    outputs, warnings = render_chart(df, spec, custom_theme, panel_frames=panel_frames if spec.chart_type == "multi" else None)

    metrics = []
    if spec.chart_type in ("roc", "pr"):
        for name, truth, scores in _classification_groups(df, spec, []):
            value = _roc_points(truth, scores)[2] if spec.chart_type == "roc" else _pr_points(truth, scores)[2]
            metrics.append({"group": None if name is None else str(name), "n": int(len(truth)),
                            "positives": int((truth == 1).sum()), "negatives": int((truth == 0).sum()),
                            "positive_label": spec.positive_label or "1", "auc" if spec.chart_type == "roc" else "ap": value})
    panel_metadata = []
    for index, (panel, frame, source_info) in enumerate(zip(spec.panels, panel_frames, panel_sources)):
        effective = _effective_panel_spec(panel, spec)
        panel_metadata.append({
            "panel_index": index, "panel_letter": LETTERS[index], **source_info,
            **_frame_render_metadata(frame, effective),
            "effective_axes": {key: getattr(effective, key) for key in ("x_label", "y_label", "x_range", "y_range", "legend_show")},
            "chart_type": panel.chart_type,
            "significance": _significance_results(frame, effective, []) if panel.chart_type == "bar" else [],
        })
    metadata = {
        "source_sha256": file.sha256, "source_file_id": file.id, "source_sheet": resolved_main_sheet,
        **_frame_render_metadata(df, spec), "spec_snapshot": spec.model_dump(),
        "classification_metrics": metrics, "panels": panel_metadata,
        "significance": _significance_results(df, spec, []) if spec.chart_type == "bar" else [],
        "warnings": list(dict.fromkeys(warnings)),
        "methods": {"roc": "threshold-grouped trapezoidal AUC", "pr": "non-interpolated average precision",
                    "ci95": "Student t interval, unknown population variance",
                    "significance": {"test": "welch_t_two_sided", "y_field": spec.significance_y_field or "first Y series",
                                     "p_adjust": spec.p_adjust, "comparison_limit": 6, "correction_family": "valid comparisons within each panel"}},
    }
    if panel_metadata:
        metadata["rendered_rows_total"] = sum(p["source_rows"] for p in panel_metadata)
        metadata["valid_rows_total"] = sum(p["valid_rows"] for p in panel_metadata)

    chart_id = data_in.get("chart_id")
    chart = db.get(ChartSpec, chart_id) if chart_id else None
    if chart and chart.owner_id != user.id:
        raise ValueError("无权修改该图表")

    def ensure_current_request():
        if chart_id:
            latest = (db.query(Job).filter(
                Job.user_id == user.id, Job.job_type == "chart_generate",
                Job.input_data["chart_id"].as_string() == chart_id,
            ).order_by(Job.created_at.desc(), Job.id.desc()).first())
            if latest and latest.id != job.id:
                raise ValidationError("图表已有更新请求，已丢弃过期任务产物")

    ensure_current_request()
    if not chart:
        chart = ChartSpec(
            project_id=job.project_id,
            owner_id=user.id,
            source_file_id=file.id,
            chart_type=spec.chart_type,
            chart_name=spec.chart_name,
        )
        db.add(chart)
    chart.chart_name = spec.chart_name
    chart.source_file_id = file.id
    chart.chart_type = spec.chart_type
    chart.chart_config = spec.model_dump()
    chart.theme_id = spec.theme_id
    db.flush()

    stem = spec.chart_name or "chart"
    files, old_keys = {}, []
    try:
        for fmt in FIGURE_FORMATS:
            files[fmt] = register_file(db, user, job.project_id, f"{stem}.{fmt}", outputs[fmt],
                                       "charts", f".{fmt}", source_file_id=file.id, commit=False)
        ensure_current_request()
        for fmt, attr in (("svg", "svg_file_id"), ("png", "png_file_id"),
                          ("pdf", "pdf_file_id"), ("tiff", "tiff_file_id")):
            old_id = getattr(chart, attr, None)
            if old_id:
                old = db.get(File, old_id)
                if old:
                    record_output(old.storage_key)
                    old_keys.append(old.storage_key)
                    db.delete(old)
            setattr(chart, attr, files[fmt].id)
        # A single publish point: old references remain valid until all four
        # replacement files exist. Physical old-file cleanup follows commit.
        result = {
            "chart_id": chart.id, "svg_file_id": files["svg"].id, "png_file_id": files["png"].id,
            "pdf_file_id": files["pdf"].id, "tiff_file_id": files["tiff"].id,
            "warnings": warnings, "data_rows": int(df.shape[0]), "render_metadata": metadata,
        }
        if job.job_type == "chart_generate":
            from sqlalchemy import update
            statement = update(Job).where(Job.id == job.id, Job.status == "RUNNING")
            if lease_started_at is not None:
                statement = statement.where(Job.input_data["_worker_lease"]["started_at"].as_string() == lease_started_at)
            published = db.execute(statement.values(result_data=result, status="SUCCEEDED", progress=100,
                                                     error_message="", completed_at=utcnow()).execution_options(synchronize_session=False))
            if published.rowcount != 1:
                raise ValidationError("图表任务已过期或中断，已回滚未发布产物")
        db.commit()
        if job.job_type == "chart_generate":
            db.refresh(job)
    except Exception:
        new_keys = [f.storage_key for f in files.values()]
        db.rollback()
        for key in new_keys:
            storage.delete_key(key)
        raise
    for key in old_keys:
        try:
            storage.delete_key(key)
        except OSError:
            import logging
            logging.getLogger(__name__).warning("old chart file cleanup deferred: %s", key, exc_info=True)
    return result
