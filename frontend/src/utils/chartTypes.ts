export type FieldRole = "x" | "y" | "group" | "truth" | "time" | "event";

export interface ChartTypeMeta {
  value: string;
  label: string;
  group: "基础图表" | "科研统计" | "多面板";
  icon: string;
  xLabel?: string;
  yLabel?: string;
  yMode: "multi" | "single" | "none";
  numericY: boolean;
  showGroup?: boolean;
  description: string;
  xOptional?: boolean;
}

export const CHART_TYPES: ChartTypeMeta[] = [
  { value: "bar", label: "柱状图", group: "基础图表", icon: "Histogram", xLabel: "X 轴字段（分类）", yLabel: "Y 轴字段（数值）", yMode: "multi", numericY: true, description: "分组 / 堆叠对比" },
  { value: "line", label: "折线图", group: "基础图表", icon: "TrendCharts", xLabel: "X 轴字段（可选）", yLabel: "Y 轴字段（数值）", yMode: "multi", numericY: true, description: "时间序列与趋势", xOptional: true },
  { value: "scatter", label: "散点图", group: "基础图表", icon: "Aim", xLabel: "X 轴字段（数值）", yLabel: "Y 轴字段（数值）", yMode: "single", numericY: true, showGroup: true, description: "变量关系与分组" },
  { value: "box", label: "箱线图", group: "基础图表", icon: "Files", yLabel: "Y 轴字段（数值）", yMode: "multi", numericY: true, showGroup: true, description: "分布与离群点" },
  { value: "heatmap", label: "热力图", group: "基础图表", icon: "Grid", xLabel: "行标签字段（可选）", yLabel: "数值列（多选）", yMode: "multi", numericY: true, description: "矩阵数值分布", xOptional: true },

  { value: "violin", label: "小提琴图", group: "科研统计", icon: "Odometer", yLabel: "Y 轴字段（数值）", yMode: "multi", numericY: true, showGroup: true, description: "分布形状与分位" },
  { value: "errorbar", label: "误差线图", group: "科研统计", icon: "DataLine", xLabel: "X 轴字段（分类）", yLabel: "Y 轴字段（数值）", yMode: "multi", numericY: true, description: "均值 ± 误差" },
  { value: "correlation", label: "相关性矩阵", group: "科研统计", icon: "Connection", yLabel: "数值字段（至少 2 个）", yMode: "multi", numericY: true, description: "Pearson 相关" },
  { value: "roc", label: "ROC 曲线", group: "科研统计", icon: "DataAnalysis", xLabel: "真值字段（二分类）", yLabel: "预测分数（数值）", yMode: "single", numericY: true, showGroup: true, description: "AUC 评估" },
  { value: "pr", label: "PR 曲线", group: "科研统计", icon: "Share", xLabel: "真值字段（二分类）", yLabel: "预测分数（数值）", yMode: "single", numericY: true, showGroup: true, description: "Precision-Recall / AP" },
  { value: "confusion", label: "混淆矩阵", group: "科研统计", icon: "Menu", xLabel: "真实标签", yLabel: "预测标签", yMode: "single", numericY: false, description: "分类计数矩阵" },
  { value: "survival", label: "生存曲线", group: "科研统计", icon: "Timer", xLabel: "时间字段（数值）", yLabel: "事件字段（0/1）", yMode: "single", numericY: true, showGroup: true, description: "Kaplan–Meier" },

  { value: "multi", label: "多面板组合", group: "多面板", icon: "CopyDocument", yMode: "none", numericY: true, description: "A/B、A/B/C、2×2" },
];

export const PANEL_TYPES = CHART_TYPES.filter((t) => t.group !== "多面板" && t.value !== "roc" && t.value !== "pr" && t.value !== "confusion" && t.value !== "survival");

export function chartTypeMeta(value: string): ChartTypeMeta {
  return CHART_TYPES.find((t) => t.value === value) || CHART_TYPES[0];
}

export const SIZE_PRESETS = [
  { key: "single", label: "单栏图", width: 3.5, height: 2.7 },
  { key: "double", label: "双栏图", width: 7.2, height: 4.2 },
  { key: "square", label: "方形图", width: 4.5, height: 4.5 },
];

export const LEGEND_LOCATIONS = [
  { value: "best", label: "图内自动" },
  { value: "upper right", label: "右上" },
  { value: "upper left", label: "左上" },
  { value: "lower right", label: "右下" },
  { value: "lower left", label: "左下" },
  { value: "outside right", label: "图外右侧" },
  { value: "below", label: "图外下方" },
  { value: "above", label: "图外上方" },
];

export const CMAPS = ["Blues", "RdBu_r", "viridis", "YlGnBu", "Greys", "magma", "coolwarm", "Reds", "Greens"];

export function defaultSpec(themeId = "nature") {
  return {
    chart_name: "未命名图表",
    chart_type: "bar",
    source_sheet: null as string | null,
    x_field: null as string | null,
    y_fields: [] as string[],
    group_field: null as string | null,
    theme_id: themeId,
    theme_overrides: {},
    width_in: 3.5,
    height_in: 2.7,
    dpi: 300,
    title: "",
    x_label: "",
    y_label: "",
    title_size: null as number | null,
    axis_label_size: null as number | null,
    tick_label_size: null as number | null,
    legend_fontsize: null as number | null,
    x_rotation: null as number | null,
    x_range: [null, null] as (number | null)[],
    y_range: [null, null] as (number | null)[],
    x_format: "",
    y_format: "",
    axis_linewidth: null as number | null,
    tick_length: null as number | null,
    tick_direction: "out",
    show_left_spine: true,
    show_bottom_spine: true,
    show_top_spine: null as boolean | null,
    show_right_spine: null as boolean | null,
    grid_show: true,
    grid_axis: "both",
    legend_show: true,
    legend_loc: "best",
    legend_ncol: 1,
    legend_frame: false,
    legend_marker_scale: 1,
    legend_title: "",
    legend_labelspacing: 0.4,
    legend_columnspacing: 1,
    bar_mode: "grouped",
    bar_labels: false,
    error_bars: false,
    error_type: "sd",
    show_n: false,
    data_labels: false,
    significance_pairs: [] as { group1: string; group2: string }[],
    significance_y_field: null as string | null,
    p_adjust: "none",
    svg_text_as_path: true,
    positive_label: null as string | null,
    sig_style: "stars",
    line_marker: true,
    point_size: 26,
    point_alpha: 0.85,
    heatmap_annotate: true,
    heatmap_cmap: null as string | null,
    box_show_outliers: true,
    panels: [] as any[],
    panel_layout: "auto",
    panel_letters: true,
    share_axes: false,
  };
}

export function numericFieldsOf(fields: { name: string; dtype: string }[]) {
  return fields.filter((f) => f.dtype === "numeric").map((f) => f.name);
}

export function autoConfigure(spec: any, profile: any) {
  if (!profile) return;
  const nums = numericFieldsOf(profile.fields);
  const text = profile.fields.find((f: any) => f.dtype !== "numeric")?.name || null;
  const meta = chartTypeMeta(spec.chart_type);
  const binary = profile.fields.find((f: any) => f.dtype === "numeric" && /真值|标签|事件|状态/.test(f.name))?.name || nums[0] || null;

  if (spec.chart_type === "multi") {
    if (!spec.panels.length) {
      spec.panels = [
        { chart_type: "bar", x_field: text, y_fields: nums.slice(0, 1), group_field: null, title: "" },
        { chart_type: "line", x_field: text, y_fields: nums.slice(0, 2), group_field: null, title: "" },
      ];
    }
    return;
  }
  if (spec.chart_type === "correlation") {
    spec.x_field = null;
    spec.group_field = null;
    spec.y_fields = nums.slice(0, Math.min(4, nums.length));
    return;
  }
  if (spec.chart_type === "confusion") {
    const labels = profile.fields.filter((f: any) => f.dtype !== "numeric");
    spec.x_field = labels[0]?.name || text;
    spec.y_fields = labels[1] ? [labels[1].name] : text ? [text] : [];
    return;
  }
  if (spec.chart_type === "roc" || spec.chart_type === "pr") {
    spec.x_field = binary;
    spec.y_fields = nums.filter((n: string) => n !== binary).slice(0, 1);
    if (!spec.y_fields.length) spec.y_fields = nums.slice(-1);
    return;
  }
  if (spec.chart_type === "survival") {
    const timeField = profile.fields.find((f: any) => f.dtype === "numeric" && /时间|time|月|天/.test(f.name))?.name || nums[0];
    spec.x_field = timeField || null;
    spec.y_fields = [binary].filter((v: string | null) => v && v !== timeField);
    return;
  }
  if (!meta.xOptional) {
    spec.x_field = spec.chart_type === "scatter" ? nums[0] || null : text;
  } else if (!spec.x_field) {
    spec.x_field = text;
  }
  if (meta.yMode === "single") {
    spec.y_fields = [nums.find((n: string) => n !== spec.x_field) || nums[0]].filter(Boolean);
  } else {
    spec.y_fields = nums.filter((n: string) => n !== spec.x_field).slice(0, meta.value === "heatmap" ? 3 : 2);
    if (!spec.y_fields.length) spec.y_fields = nums.slice(0, 1);
  }
  if (!meta.showGroup) spec.group_field = null;
}