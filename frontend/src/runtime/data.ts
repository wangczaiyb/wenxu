export interface SheetColumn {
  name: string;
  index: number;
  values: unknown[];
  numericValues: number[];
  missing: number;
  unique: number;
  dtype: "numeric" | "text" | "empty";
}

export interface LocalSheet {
  name: string;
  columns: SheetColumn[];
  rows: Record<string, unknown>[];
  rawRows: unknown[][];
  rowCount: number;
}

export interface LocalDataset {
  fileId: string;
  fileName: string;
  sheets: LocalSheet[];
}

export interface NumericSummary {
  count: number;
  missing: number;
  mean: number | null;
  sd: number | null;
  min: number | null;
  q1: number | null;
  median: number | null;
  q3: number | null;
  max: number | null;
}

declare global {
  interface Window {
    XLSX?: any;
  }
}

function normalizeHeader(value: unknown, index: number) {
  const text = value == null ? "" : String(value).trim();
  return text || `列${index + 1}`;
}

function isMissing(value: unknown) {
  return value == null || (typeof value === "string" && value.trim() === "");
}

export function toFiniteNumber(value: unknown): number | null {
  if (isMissing(value) || typeof value === "boolean") return null;
  const number = typeof value === "number" ? value : Number(String(value).trim());
  return Number.isFinite(number) ? number : null;
}

function buildSheet(name: string, rawRows: unknown[][]): LocalSheet {
  const nonEmpty = rawRows.filter((row) => row.some((cell) => !isMissing(cell)));
  if (!nonEmpty.length) return { name, columns: [], rows: [], rawRows: [], rowCount: 0 };
  const width = Math.max(...nonEmpty.map((row) => row.length));
  const headers = Array.from({ length: width }, (_, index) => normalizeHeader(nonEmpty[0][index], index));
  const counts = new Map<string, number>();
  headers.forEach((header) => counts.set(header, (counts.get(header) || 0) + 1));
  const seen = new Map<string, number>();
  const uniqueHeaders = headers.map((header) => {
    const count = (seen.get(header) || 0) + 1;
    seen.set(header, count);
    return count > 1 ? `${header}_${count}` : header;
  });
  const rows = nonEmpty.slice(1).map((row) => Object.fromEntries(uniqueHeaders.map((header, index) => [header, row[index] ?? null])));
  const columns = uniqueHeaders.map((header, index) => {
    const values = rows.map((row) => row[header] ?? null);
    const nonMissing = values.filter((value) => !isMissing(value));
    const numericValues = nonMissing.map(toFiniteNumber).filter((value): value is number => value !== null);
    return {
      name: header,
      index,
      values,
      numericValues,
      missing: values.length - nonMissing.length,
      unique: new Set(nonMissing.map((value) => String(value))).size,
      dtype: nonMissing.length === 0 ? "empty" : numericValues.length / nonMissing.length >= 0.8 ? "numeric" : "text",
    } satisfies SheetColumn;
  });
  return { name, columns, rows, rawRows: nonEmpty.slice(1), rowCount: rows.length };
}

export async function readLocalDataset(file: File): Promise<LocalDataset> {
  const XLSX = window.XLSX;
  if (!XLSX) throw new Error("本地表格引擎未加载，请刷新页面后重试。");
  const lower = file.name.toLowerCase();
  let workbook: any;
  if (lower.endsWith(".csv") || lower.endsWith(".tsv") || lower.endsWith(".txt")) {
    const text = await file.text();
    workbook = XLSX.read(text, { type: "string", codepage: 65001, raw: true });
  } else {
    const buffer = await file.arrayBuffer();
    workbook = XLSX.read(buffer, { type: "array", cellDates: true, cellNF: false, cellText: false });
  }
  const sheets = workbook.SheetNames.map((name: string) => {
    const rows = XLSX.utils.sheet_to_json(workbook.Sheets[name], { header: 1, raw: true, defval: null, blankrows: false });
    return buildSheet(name, rows as unknown[][]);
  });
  return { fileId: "", fileName: file.name, sheets };
}

export function summarizeNumeric(values: number[], totalRows: number): NumericSummary {
  if (!values.length) return { count: 0, missing: totalRows, mean: null, sd: null, min: null, q1: null, median: null, q3: null, max: null };
  const sorted = [...values].sort((a, b) => a - b);
  const mean = values.reduce((sum, value) => sum + value, 0) / values.length;
  const variance = values.length > 1 ? values.reduce((sum, value) => sum + (value - mean) ** 2, 0) / (values.length - 1) : 0;
  const quantile = (p: number) => {
    const position = (sorted.length - 1) * p;
    const base = Math.floor(position);
    const rest = position - base;
    return sorted[base + 1] === undefined ? sorted[base] : sorted[base] + rest * (sorted[base + 1] - sorted[base]);
  };
  return {
    count: values.length,
    missing: totalRows - values.length,
    mean,
    sd: values.length > 1 ? Math.sqrt(variance) : null,
    min: sorted[0],
    q1: quantile(0.25),
    median: quantile(0.5),
    q3: quantile(0.75),
    max: sorted[sorted.length - 1],
  };
}

export function pearson(xs: number[], ys: number[]): number | null {
  if (xs.length !== ys.length || xs.length < 2) return null;
  const mx = xs.reduce((sum, value) => sum + value, 0) / xs.length;
  const my = ys.reduce((sum, value) => sum + value, 0) / ys.length;
  let covariance = 0, vx = 0, vy = 0;
  for (let index = 0; index < xs.length; index++) {
    const dx = xs[index] - mx, dy = ys[index] - my;
    covariance += dx * dy;
    vx += dx * dx;
    vy += dy * dy;
  }
  if (!vx || !vy) return null;
  return covariance / Math.sqrt(vx * vy);
}

export function histogram(values: number[], bins = 10) {
  if (!values.length) return { counts: [] as number[], edges: [] as number[] };
  const min = Math.min(...values), max = Math.max(...values);
  if (min === max) return { counts: [values.length], edges: [min, max] };
  const step = (max - min) / bins;
  const edges = Array.from({ length: bins + 1 }, (_, index) => min + step * index);
  const counts = Array.from({ length: bins }, () => 0);
  values.forEach((value) => {
    const index = Math.min(bins - 1, Math.floor((value - min) / step));
    counts[index]++;
  });
  return { counts, edges };
}

export function csvEscape(value: unknown) {
  const text = value == null ? "" : String(value);
  return /[",\n]/.test(text) ? `"${text.replace(/"/g, '""')}"` : text;
}

export function rowsToCsv(rows: unknown[][]) {
  return rows.map((row) => row.map(csvEscape).join(",")).join("\r\n");
}
