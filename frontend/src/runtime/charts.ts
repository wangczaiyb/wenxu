import * as echarts from "echarts";
import type { EChartsOption, SeriesOption } from "echarts";
import { toFiniteNumber } from "@/runtime/data";
import type { LocalSheet, SheetColumn } from "@/runtime/data";

export type BrowserChartType = "bar" | "line" | "scatter" | "box" | "heatmap";

export interface ChartFieldMapping {
  xField: string;
  yFields: string[];
  groupField?: string;
}

export interface ChartAppearance {
  title: string;
  width: number;
  height: number;
  palette: string[];
  showLegend: boolean;
  showGrid: boolean;
  pointSize: number;
  lineWidth: number;
}

export interface ChartBuildStats {
  sourceRows: number;
  validRows: number;
  excludedRows: number;
  seriesCount: number;
  categoryCount: number;
  boxCount?: number;
  outlierCount?: number;
  heatmapCells?: number;
}

export interface ChartBuildResult {
  option: EChartsOption;
  warnings: string[];
  stats: ChartBuildStats;
}

export interface BoxSummary {
  count: number;
  min: number;
  q1: number;
  median: number;
  q3: number;
  max: number;
  lowerWhisker: number;
  upperWhisker: number;
  outliers: number[];
  values: [number, number, number, number, number];
}

export interface ChartExportResult {
  blob: Blob;
  width: number;
  height: number;
}

const DEFAULT_PALETTE = ["#245BDB", "#0F8A83", "#D97706", "#7C3AED", "#DC2626", "#0891B2"];

function columnByName(sheet: LocalSheet, name: string): SheetColumn | undefined {
  return sheet.columns.find((column) => column.name === name);
}

function isMissing(value: unknown): boolean {
  return value == null || (typeof value === "string" && value.trim() === "");
}

function categoryLabel(value: unknown): string {
  if (value instanceof Date) return value.toISOString();
  return String(value).trim();
}

function cleanPalette(palette: string[]): string[] {
  const cleaned = palette.map((color) => color.trim()).filter(Boolean);
  return cleaned.length ? cleaned : DEFAULT_PALETTE;
}

function baseOption(appearance: ChartAppearance, type: BrowserChartType): EChartsOption {
  const palette = cleanPalette(appearance.palette);
  return {
    animation: false,
    color: palette,
    backgroundColor: "#ffffff",
    textStyle: { fontFamily: "Inter, system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', 'PingFang SC', 'Microsoft YaHei', sans-serif" },
    title: appearance.title.trim()
      ? { text: appearance.title.trim(), left: "center", top: 8, textStyle: { fontSize: 16, fontWeight: 600, color: "#1d1d1f" } }
      : { show: false },
    tooltip: {
      trigger: type === "heatmap" ? "item" : "axis",
      confine: true,
      backgroundColor: "rgba(255,255,255,0.96)",
      borderColor: "#dedee3",
      textStyle: { color: "#1d1d1f", fontSize: 12 },
    },
    grid: { left: 56, right: 24, top: appearance.title.trim() ? 56 : 28, bottom: 56, containLabel: true },
  };
}

function axisStyle(showGrid: boolean) {
  return {
    axisLine: { lineStyle: { color: "#9aa3af" } },
    axisTick: { show: true, lineStyle: { color: "#9aa3af" } },
    axisLabel: { color: "#4b5563", fontSize: 11 },
    splitLine: { show: showGrid, lineStyle: { color: "#e8ebef", type: "solid" as const } },
  };
}

function emptyResult(appearance: ChartAppearance, type: BrowserChartType, sourceRows: number, warning: string): ChartBuildResult {
  return {
    option: baseOption(appearance, type),
    warnings: [warning],
    stats: { sourceRows, validRows: 0, excludedRows: sourceRows, seriesCount: 0, categoryCount: 0 },
  };
}

function buildCategorySeries(
  sheet: LocalSheet,
  type: "bar" | "line",
  mapping: ChartFieldMapping,
  appearance: ChartAppearance,
): ChartBuildResult {
  const xColumn = columnByName(sheet, mapping.xField);
  const yColumns = mapping.yFields.map((name) => columnByName(sheet, name)).filter((column): column is SheetColumn => Boolean(column));
  const groupColumn = mapping.groupField ? columnByName(sheet, mapping.groupField) : undefined;
  if (!xColumn || !yColumns.length) {
    return emptyResult(appearance, type, sheet.rowCount, "请选择 X 字段和至少一个数值 Y 字段。");
  }
  if (mapping.groupField && !groupColumn) {
    return emptyResult(appearance, type, sheet.rowCount, "分组字段不存在，请重新选择。");
  }

  const useValueX = type === "line" && xColumn.dtype === "numeric";
  const categoryLabels: string[] = [];
  if (!useValueX) {
    const seen = new Set<string>();
    for (const row of sheet.rows) {
      const value = row[xColumn.name];
      if (isMissing(value)) continue;
      const label = categoryLabel(value);
      if (!seen.has(label)) {
        seen.add(label);
        categoryLabels.push(label);
      }
    }
    if (xColumn.dtype === "numeric") {
      categoryLabels.sort((a, b) => (toFiniteNumber(a) ?? 0) - (toFiniteNumber(b) ?? 0));
    }
  }
  const categoryIndexes = new Map(categoryLabels.map((label, index) => [label, index]));
  const groups = new Map<string, Map<string, Array<[number, number]>>>();
  const categorySums = new Map<string, Map<string, Map<number, { sum: number; count: number }>>>();
  let validRows = 0;
  let aggregatedCells = 0;

  for (const row of sheet.rows) {
    const xValue = row[xColumn.name];
    if (isMissing(xValue)) continue;
    if (groupColumn && isMissing(row[groupColumn.name])) continue;
    const xIndex = useValueX ? toFiniteNumber(xValue) : categoryIndexes.get(categoryLabel(xValue));
    if (xIndex === undefined || (useValueX && xIndex === null)) continue;
    const groupLabel = groupColumn ? categoryLabel(row[groupColumn.name]) : "全部数据";
    let group = groups.get(groupLabel);
    if (!group) {
      group = new Map();
      groups.set(groupLabel, group);
    }
    let rowHasValue = false;
    for (const yColumn of yColumns) {
      const yValue = toFiniteNumber(row[yColumn.name]);
      if (yValue === null) continue;
      rowHasValue = true;
      if (useValueX) {
        let fieldPoints = group.get(yColumn.name);
        if (!fieldPoints) {
          fieldPoints = [];
          group.set(yColumn.name, fieldPoints);
        }
        fieldPoints.push([xIndex as number, yValue]);
      } else {
        let groupSums = categorySums.get(groupLabel);
        if (!groupSums) {
          groupSums = new Map();
          categorySums.set(groupLabel, groupSums);
        }
        let fieldSums = groupSums.get(yColumn.name);
        if (!fieldSums) {
          fieldSums = new Map();
          groupSums.set(yColumn.name, fieldSums);
        }
        const numericX = xIndex as number;
        const cell = fieldSums.get(numericX) ?? { sum: 0, count: 0 };
        cell.sum += yValue;
        cell.count += 1;
        fieldSums.set(numericX, cell);
      }
    }
    if (rowHasValue) validRows += 1;
  }

  // Category charts aggregate duplicate X values by their actual mean; value-X lines keep each observation.
  if (!useValueX) {
    for (const fields of categorySums.values()) {
      for (const sums of fields.values()) {
        aggregatedCells += Array.from(sums.values()).filter((cell) => cell.count > 1).length;
      }
    }
  }

  const series: SeriesOption[] = [];
  const palette = cleanPalette(appearance.palette);
  for (const [groupLabel, fields] of groups) {
    for (const yColumn of yColumns) {
      const points: Array<[number, number]> = useValueX
        ? [...(fields.get(yColumn.name) || [])]
        : Array.from(categorySums.get(groupLabel)?.get(yColumn.name) || [], ([x, cell]) => [x, cell.sum / cell.count] as [number, number]);
      if (!points.length) continue;
      if (useValueX) points.sort((a, b) => a[0] - b[0]);
      const name = groupColumn ? `${groupLabel} · ${yColumn.name}` : yColumn.name;
      const color = palette[series.length % palette.length];
      series.push(type === "bar"
        ? { name, type: "bar", data: points, itemStyle: { color, borderRadius: [3, 3, 0, 0] }, emphasis: { focus: "series" } }
        : { name, type: "line", data: points, smooth: false, showSymbol: true, symbolSize: Math.max(3, Math.min(12, appearance.pointSize)), lineStyle: { width: appearance.lineWidth, color }, itemStyle: { color }, emphasis: { focus: "series" } });
    }
  }

  const option = baseOption(appearance, type);
  option.xAxis = useValueX
    ? { type: "value", name: xColumn.name, ...axisStyle(appearance.showGrid) }
    : { type: "category", data: categoryLabels, name: xColumn.name, ...axisStyle(appearance.showGrid), axisLabel: { ...axisStyle(appearance.showGrid).axisLabel, rotate: categoryLabels.length > 8 ? 28 : 0, interval: "auto" } };
  option.yAxis = { type: "value", name: yColumns.length === 1 ? yColumns[0].name : "数值", ...axisStyle(appearance.showGrid) };
  option.series = series;
  if (appearance.showLegend && series.length > 1) {
    option.legend = { top: appearance.title.trim() ? 34 : 10, type: "scroll", textStyle: { color: "#4b5563", fontSize: 11 } };
  }

  const warnings: string[] = [];
  if (!series.length) warnings.push("所选字段没有同时有效的 X/Y 数据，未绘制任何系列。");
  if (validRows < sheet.rowCount) warnings.push(`已排除 ${sheet.rowCount - validRows} 行缺失或无效数据；缺失值未按 0 处理。`);
  if (!useValueX && aggregatedCells > 0) warnings.push(`相同 X 类别的 ${aggregatedCells} 组记录按有效值均值聚合后绘制。`);
  return {
    option,
    warnings,
    stats: { sourceRows: sheet.rowCount, validRows, excludedRows: sheet.rowCount - validRows, seriesCount: series.length, categoryCount: useValueX ? 0 : categoryLabels.length },
  };
}

function buildScatter(
  sheet: LocalSheet,
  mapping: ChartFieldMapping,
  appearance: ChartAppearance,
): ChartBuildResult {
  const xColumn = columnByName(sheet, mapping.xField);
  const yColumns = mapping.yFields.map((name) => columnByName(sheet, name)).filter((column): column is SheetColumn => Boolean(column));
  const groupColumn = mapping.groupField ? columnByName(sheet, mapping.groupField) : undefined;
  if (!xColumn || !yColumns.length) return emptyResult(appearance, "scatter", sheet.rowCount, "请选择 X 字段和至少一个数值 Y 字段。");
  if (mapping.groupField && !groupColumn) return emptyResult(appearance, "scatter", sheet.rowCount, "分组字段不存在，请重新选择。");

  const groups = new Map<string, Array<[number, number]>>();
  let validRows = 0;
  for (const row of sheet.rows) {
    const xValue = toFiniteNumber(row[xColumn.name]);
    if (xValue === null) continue;
    if (groupColumn && isMissing(row[groupColumn.name])) continue;
    const groupLabel = groupColumn ? categoryLabel(row[groupColumn.name]) : "全部数据";
    let rowHasValue = false;
    for (const yColumn of yColumns) {
      const yValue = toFiniteNumber(row[yColumn.name]);
      if (yValue === null) continue;
      rowHasValue = true;
      const key = groupColumn ? `${groupLabel} · ${yColumn.name}` : yColumn.name;
      const points = groups.get(key) ?? [];
      points.push([xValue, yValue]);
      groups.set(key, points);
    }
    if (rowHasValue) validRows += 1;
  }

  const palette = cleanPalette(appearance.palette);
  const series: SeriesOption[] = Array.from(groups, ([name, data], index) => ({
    name,
    type: "scatter",
    data,
    symbolSize: appearance.pointSize,
    itemStyle: { color: palette[index % palette.length], opacity: 0.72, borderColor: "#ffffff", borderWidth: 0.5 },
    emphasis: { focus: "series" },
  }));
  const option = baseOption(appearance, "scatter");
  option.xAxis = { type: "value", name: xColumn.name, ...axisStyle(appearance.showGrid) };
  option.yAxis = { type: "value", name: yColumns.length === 1 ? yColumns[0].name : "数值", ...axisStyle(appearance.showGrid) };
  option.series = series;
  if (appearance.showLegend && series.length > 1) option.legend = { top: appearance.title.trim() ? 34 : 10, type: "scroll", textStyle: { color: "#4b5563", fontSize: 11 } };
  const warnings: string[] = [];
  if (!series.length) warnings.push("没有同时有效的数值 X/Y 数据。");
  if (validRows < sheet.rowCount) warnings.push(`已排除 ${sheet.rowCount - validRows} 行缺失或无效数据；缺失值未按 0 处理。`);
  return { option, warnings, stats: { sourceRows: sheet.rowCount, validRows, excludedRows: sheet.rowCount - validRows, seriesCount: series.length, categoryCount: 0 } };
}

function quantile(sorted: number[], probability: number): number {
  if (!sorted.length) return Number.NaN;
  const position = (sorted.length - 1) * probability;
  const lower = Math.floor(position);
  const upper = Math.ceil(position);
  if (lower === upper) return sorted[lower];
  return sorted[lower] + (sorted[upper] - sorted[lower]) * (position - lower);
}

export function computeBoxSummary(input: number[]): BoxSummary | null {
  const values = input.filter((value) => Number.isFinite(value)).sort((a, b) => a - b);
  if (!values.length) return null;
  const q1 = quantile(values, 0.25);
  const median = quantile(values, 0.5);
  const q3 = quantile(values, 0.75);
  const iqr = q3 - q1;
  const lowerFence = q1 - 1.5 * iqr;
  const upperFence = q3 + 1.5 * iqr;
  const inliers = values.filter((value) => value >= lowerFence && value <= upperFence);
  const outliers = values.filter((value) => value < lowerFence || value > upperFence);
  const lowerWhisker = inliers[0] ?? values[0];
  const upperWhisker = inliers[inliers.length - 1] ?? values[values.length - 1];
  return {
    count: values.length,
    min: values[0],
    q1,
    median,
    q3,
    max: values[values.length - 1],
    lowerWhisker,
    upperWhisker,
    outliers,
    values: [lowerWhisker, q1, median, q3, upperWhisker],
  };
}

function buildBoxPlot(
  sheet: LocalSheet,
  mapping: ChartFieldMapping,
  appearance: ChartAppearance,
): ChartBuildResult {
  const yColumns = mapping.yFields.map((name) => columnByName(sheet, name)).filter((column): column is SheetColumn => Boolean(column));
  const groupColumn = mapping.groupField ? columnByName(sheet, mapping.groupField) : undefined;
  const xColumn = mapping.xField ? columnByName(sheet, mapping.xField) : undefined;
  if (!yColumns.length) return emptyResult(appearance, "box", sheet.rowCount, "请至少选择一个数值 Y 字段。");
  if (mapping.groupField && !groupColumn) return emptyResult(appearance, "box", sheet.rowCount, "分组字段不存在，请重新选择。");

  const categoryColumn = groupColumn ?? xColumn;
  let categories: string[] = [];
  if (categoryColumn) {
    const seen = new Set<string>();
    for (const row of sheet.rows) {
      const value = row[categoryColumn.name];
      if (isMissing(value)) continue;
      const label = categoryLabel(value);
      if (!seen.has(label)) {
        seen.add(label);
        categories.push(label);
      }
    }
  } else {
    categories = yColumns.map((column) => column.name);
  }

  const palette = cleanPalette(appearance.palette);
  const series: SeriesOption[] = [];
  const outlierSeries: SeriesOption[] = [];
  let boxCount = 0;
  let outlierCount = 0;
  let validRows = 0;
  const validRowSet = new Set<number>();

  yColumns.forEach((yColumn, yIndex) => {
    const boxes: Array<[number, number, number, number, number] | ["-", "-", "-", "-", "-"]> = [];
    const outliers: Array<[number, number]> = [];
    categories.forEach((category, categoryIndex) => {
      const values: number[] = [];
      sheet.rows.forEach((row, rowIndex) => {
        if (categoryColumn) {
          const categoryValue = row[categoryColumn.name];
          if (isMissing(categoryValue) || categoryLabel(categoryValue) !== category) return;
        } else if (yColumn.name !== category) {
          return;
        }
        const value = toFiniteNumber(row[yColumn.name]);
        if (value === null) return;
        values.push(value);
        validRowSet.add(rowIndex);
      });
      const summary = computeBoxSummary(values);
      if (!summary) {
        boxes.push(["-", "-", "-", "-", "-"]);
        return;
      }
      boxes.push(summary.values);
      boxCount += 1;
      outlierCount += summary.outliers.length;
      summary.outliers.forEach((value) => outliers.push([categoryIndex, value]));
    });
    const color = palette[yIndex % palette.length];
    series.push({
      name: yColumn.name,
      type: "boxplot",
      data: boxes,
      itemStyle: { color, borderColor: color, borderWidth: Math.max(1, appearance.lineWidth) },
      emphasis: { focus: "series" },
    });
    if (outliers.length) {
      outlierSeries.push({
        name: `${yColumn.name} 离群点`,
        type: "scatter",
        data: outliers,
        symbolSize: Math.max(3, Math.min(10, appearance.pointSize)),
        itemStyle: { color, opacity: 0.7 },
        tooltip: { show: true },
      });
    }
  });

  validRows = validRowSet.size;
  const option = baseOption(appearance, "box");
  option.xAxis = { type: "category", data: categories, name: categoryColumn?.name, ...axisStyle(appearance.showGrid), axisLabel: { ...axisStyle(appearance.showGrid).axisLabel, rotate: categories.length > 8 ? 28 : 0 } };
  option.yAxis = { type: "value", name: yColumns.length === 1 ? yColumns[0].name : "数值", ...axisStyle(appearance.showGrid) };
  option.series = [...series, ...outlierSeries];
  if (appearance.showLegend && series.length + outlierSeries.length > 1) {
    option.legend = { top: appearance.title.trim() ? 34 : 10, type: "scroll", textStyle: { color: "#4b5563", fontSize: 11 } };
  }
  const warnings = [`箱体按 1.5×IQR 计算 Q1、中位数、Q3 与须线；共 ${boxCount} 个箱体、${outlierCount} 个离群点。`];
  if (validRows < sheet.rowCount) warnings.push(`已排除 ${sheet.rowCount - validRows} 行缺失或无效数据；缺失值未按 0 处理。`);
  if (!boxCount) warnings.push("所选字段没有有效数据。");
  return {
    option,
    warnings,
    stats: { sourceRows: sheet.rowCount, validRows, excludedRows: sheet.rowCount - validRows, seriesCount: series.length + outlierSeries.length, categoryCount: categories.length, boxCount, outlierCount },
  };
}

interface HeatCell {
  sum: number;
  count: number;
}

function buildHeatmap(
  sheet: LocalSheet,
  mapping: ChartFieldMapping,
  appearance: ChartAppearance,
): ChartBuildResult {
  const xColumn = columnByName(sheet, mapping.xField);
  const yColumns = mapping.yFields.map((name) => columnByName(sheet, name)).filter((column): column is SheetColumn => Boolean(column));
  const groupColumn = mapping.groupField ? columnByName(sheet, mapping.groupField) : undefined;
  if (!xColumn || !yColumns.length) return emptyResult(appearance, "heatmap", sheet.rowCount, "请选择 X 分类字段和至少一个数值 Y 字段。");
  if (mapping.groupField && !groupColumn) return emptyResult(appearance, "heatmap", sheet.rowCount, "分组字段不存在，请重新选择。");

  const categories: string[] = [];
  const categoryIndexes = new Map<string, number>();
  for (const row of sheet.rows) {
    const value = row[xColumn.name];
    if (isMissing(value)) continue;
    const label = categoryLabel(value);
    if (!categoryIndexes.has(label)) {
      categoryIndexes.set(label, categories.length);
      categories.push(label);
    }
  }

  const groupLabels: string[] = [];
  if (groupColumn) {
    const seen = new Set<string>();
    for (const row of sheet.rows) {
      const value = row[groupColumn.name];
      if (isMissing(value)) continue;
      const label = categoryLabel(value);
      if (!seen.has(label)) {
        seen.add(label);
        groupLabels.push(label);
      }
    }
  }

  const rowLabels: string[] = [];
  if (groupColumn) {
    for (const group of groupLabels) {
      for (const yColumn of yColumns) rowLabels.push(`${group} · ${yColumn.name}`);
    }
  } else {
    rowLabels.push(...yColumns.map((column) => column.name));
  }

  const cells = new Map<string, HeatCell>();
  let validRows = 0;
  for (const row of sheet.rows) {
    const xValue = row[xColumn.name];
    if (isMissing(xValue)) continue;
    const categoryIndex = categoryIndexes.get(categoryLabel(xValue));
    if (categoryIndex === undefined) continue;
    const groupLabel = groupColumn ? categoryLabel(row[groupColumn.name]) : "";
    if (groupColumn && isMissing(row[groupColumn.name])) continue;
    let rowHasValue = false;
    yColumns.forEach((yColumn, yIndex) => {
      const value = toFiniteNumber(row[yColumn.name]);
      if (value === null) return;
      rowHasValue = true;
      const rowIndex = groupColumn ? groupLabels.indexOf(groupLabel) * yColumns.length + yIndex : yIndex;
      const key = `${rowIndex}:${categoryIndex}`;
      const cell = cells.get(key) ?? { sum: 0, count: 0 };
      cell.sum += value;
      cell.count += 1;
      cells.set(key, cell);
    });
    if (rowHasValue) validRows += 1;
  }

  const data: Array<[number, number, number | null]> = [];
  const values: number[] = [];
  for (let rowIndex = 0; rowIndex < rowLabels.length; rowIndex += 1) {
    for (let categoryIndex = 0; categoryIndex < categories.length; categoryIndex += 1) {
      const cell = cells.get(`${rowIndex}:${categoryIndex}`);
      if (!cell?.count) {
        data.push([categoryIndex, rowIndex, null]);
      } else {
        const mean = cell.sum / cell.count;
        values.push(mean);
        data.push([categoryIndex, rowIndex, mean]);
      }
    }
  }

  const palette = cleanPalette(appearance.palette);
  const min = values.length ? Math.min(...values) : 0;
  const max = values.length ? Math.max(...values) : 1;
  const option = baseOption(appearance, "heatmap");
  option.xAxis = { type: "category", data: categories, name: xColumn.name, ...axisStyle(appearance.showGrid), axisLabel: { ...axisStyle(appearance.showGrid).axisLabel, rotate: categories.length > 8 ? 28 : 0 } };
  option.yAxis = { type: "category", data: rowLabels, name: groupColumn ? `${groupColumn.name} / 数值字段` : "数值字段", ...axisStyle(appearance.showGrid), axisLabel: { ...axisStyle(appearance.showGrid).axisLabel, fontSize: 10 } };
  option.visualMap = {
    min: min === max ? min - 0.5 : min,
    max: min === max ? max + 0.5 : max,
    calculable: false,
    show: appearance.showLegend,
    orient: "horizontal",
    left: "center",
    bottom: 4,
    textStyle: { color: "#4b5563", fontSize: 10 },
    inRange: { color: palette.length >= 2 ? palette : [palette[0], "#ffffff"] },
  };
  option.series = [{
    name: "均值",
    type: "heatmap",
    data,
    label: { show: true, fontSize: 9, color: "#1f2937", formatter: (params: unknown) => {
      const point = params as { data?: [number, number, number | null] };
      const value = point.data?.[2];
      return typeof value === "number" ? formatCompact(value) : "无数据";
    } },
    itemStyle: { borderColor: "#ffffff", borderWidth: 1 },
    emphasis: { itemStyle: { shadowBlur: 8, shadowColor: "rgba(0,0,0,0.18)" } },
  }];
  option.tooltip = {
    trigger: "item",
    confine: true,
    formatter: (params: unknown) => {
      const point = params as { data?: [number, number, number | null]; name?: string };
      const tuple = point.data;
      if (!tuple) return "无数据";
      const value = tuple[2];
      const cell = typeof value === "number" ? cells.get(`${tuple[1]}:${tuple[0]}`) : undefined;
      return `${rowLabels[tuple[1]]} × ${categories[tuple[0]]}<br/>${cell ? `均值 ${formatCompact(value ?? 0)} · n=${cell.count}` : "无有效数据（已遮蔽）"}`;
    },
  };
  const warnings = ["热力图按 X 类别与行字段聚合有效数值的均值；无有效数据的单元格保留为空，不补 0。"];
  if (validRows < sheet.rowCount) warnings.push(`已排除 ${sheet.rowCount - validRows} 行缺失或无效数据。`);
  return {
    option,
    warnings,
    stats: { sourceRows: sheet.rowCount, validRows, excludedRows: sheet.rowCount - validRows, seriesCount: 1, categoryCount: categories.length, heatmapCells: values.length },
  };
}

function formatCompact(value: number): string {
  if (!Number.isFinite(value)) return "—";
  if (value !== 0 && (Math.abs(value) >= 10000 || Math.abs(value) < 0.001)) return value.toExponential(2);
  return Number(value.toPrecision(5)).toString();
}

export function buildBrowserChartOption(
  sheet: LocalSheet,
  type: BrowserChartType,
  mapping: ChartFieldMapping,
  appearance: ChartAppearance,
): ChartBuildResult {
  const safeMapping: ChartFieldMapping = {
    xField: mapping.xField,
    yFields: mapping.yFields.filter(Boolean),
    groupField: mapping.groupField || undefined,
  };
  switch (type) {
    case "bar":
    case "line":
      return buildCategorySeries(sheet, type, safeMapping, appearance);
    case "scatter":
      return buildScatter(sheet, safeMapping, appearance);
    case "box":
      return buildBoxPlot(sheet, safeMapping, appearance);
    case "heatmap":
      return buildHeatmap(sheet, safeMapping, appearance);
  }
}

function exportSize(width: number, height: number, dpi: number) {
  if (!Number.isFinite(width) || !Number.isFinite(height) || width <= 0 || height <= 0) throw new Error("图表宽高必须为正数。");
  if (![150, 300, 600].includes(dpi)) throw new Error("仅支持 150、300、600 DPI。");
  const pixelWidth = Math.max(1, Math.round((width * dpi) / 96));
  const pixelHeight = Math.max(1, Math.round((height * dpi) / 96));
  if (pixelWidth * pixelHeight > 50_000_000) throw new Error("导出像素总量超过 5000 万，请减小图表宽高或 DPI。");
  return { pixelWidth, pixelHeight };
}

function createOffscreenHost(width: number, height: number): HTMLDivElement {
  const host = document.createElement("div");
  host.setAttribute("aria-hidden", "true");
  host.style.cssText = `position:fixed;left:-10000px;top:0;width:${width}px;height:${height}px;pointer-events:none;visibility:hidden;background:#fff;`;
  document.body.appendChild(host);
  return host;
}

export function renderChartToSvg(option: EChartsOption, width: number, height: number): string {
  if (!Number.isFinite(width) || !Number.isFinite(height) || width <= 0 || height <= 0) throw new Error("图表宽高必须为正数。");
  const host = createOffscreenHost(width, height);
  try {
    const chart = echarts.init(host, undefined, { renderer: "svg", width, height });
    chart.setOption(option, true);
    const svg = chart.renderToSVGString();
    if (!svg.includes("<path") && !svg.includes("<text")) throw new Error("SVG 渲染未产生矢量内容。");
    return svg;
  } finally {
    echarts.getInstanceByDom(host)?.dispose();
    host.remove();
  }
}

function dataUrlToBlob(dataUrl: string): Blob {
  const [header, payload] = dataUrl.split(",");
  const mime = header.match(/data:([^;]+)/)?.[1] ?? "image/png";
  const binary = atob(payload);
  const bytes = new Uint8Array(binary.length);
  for (let index = 0; index < binary.length; index += 1) bytes[index] = binary.charCodeAt(index);
  return new Blob([bytes], { type: mime });
}

function loadImage(src: string): Promise<HTMLImageElement> {
  return new Promise((resolve, reject) => {
    const image = new Image();
    image.onload = () => resolve(image);
    image.onerror = () => reject(new Error("PNG 图像解码失败。"));
    image.src = src;
  });
}

export async function renderChartToPng(
  option: EChartsOption,
  width: number,
  height: number,
  dpi: number,
): Promise<ChartExportResult> {
  const { pixelWidth, pixelHeight } = exportSize(width, height, dpi);
  const host = createOffscreenHost(width, height);
  let sourceBlob: Blob;
  try {
    const chart = echarts.init(host, undefined, { renderer: "canvas", width, height });
    chart.setOption(option, true);
    const dataUrl = chart.getDataURL({ type: "png", pixelRatio: dpi / 96, backgroundColor: "#ffffff" });
    sourceBlob = dataUrlToBlob(dataUrl);
  } finally {
    echarts.getInstanceByDom(host)?.dispose();
    host.remove();
  }

  const image = await loadImage(URL.createObjectURL(sourceBlob));
  try {
    if (image.naturalWidth === pixelWidth && image.naturalHeight === pixelHeight) {
      return { blob: sourceBlob, width: pixelWidth, height: pixelHeight };
    }
    const canvas = document.createElement("canvas");
    canvas.width = pixelWidth;
    canvas.height = pixelHeight;
    const context = canvas.getContext("2d");
    if (!context) throw new Error("无法创建 PNG 导出画布。");
    context.fillStyle = "#ffffff";
    context.fillRect(0, 0, pixelWidth, pixelHeight);
    context.drawImage(image, 0, 0, pixelWidth, pixelHeight);
    const blob = await new Promise<Blob>((resolve, reject) => canvas.toBlob((result) => result ? resolve(result) : reject(new Error("PNG 编码失败。")), "image/png"));
    return { blob, width: pixelWidth, height: pixelHeight };
  } finally {
    URL.revokeObjectURL(image.src);
  }
}

export function chartPixelSize(width: number, height: number, dpi: number): { width: number; height: number } {
  const size = exportSize(width, height, dpi);
  return { width: size.pixelWidth, height: size.pixelHeight };
}

export function defaultChartPalette(): string[] {
  return [...DEFAULT_PALETTE];
}
