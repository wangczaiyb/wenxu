"""CSV/XLSX import, profiling, descriptive statistics, correlation."""
import io
import math

import numpy as np
import pandas as pd
from openpyxl import load_workbook

from app.core.errors import ValidationError

PREVIEW_ROWS = 50


def json_safe(value):
    """Return JSON primitives, preserving undefined statistics as null, never zero."""
    if isinstance(value, dict):
        return {str(k): json_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, np.ndarray)):
        return [json_safe(v) for v in value]
    if value is None or value is pd.NA or value is pd.NaT:
        return None
    if isinstance(value, np.generic):
        return json_safe(value.item())
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return value


def list_sheets(data: bytes) -> list[str]:
    wb = load_workbook(io.BytesIO(data), read_only=True)
    try:
        return wb.sheetnames
    finally:
        wb.close()


def load_dataframe(data: bytes, ext: str, sheet: str | None = None) -> pd.DataFrame:
    try:
        if ext == ".csv":
            try:
                text = data.decode("utf-8-sig")
            except UnicodeDecodeError:
                text = data.decode("gbk")
            df = pd.read_csv(io.StringIO(text))
        elif ext == ".xlsx":
            df = pd.read_excel(io.BytesIO(data), sheet_name=sheet or 0)
        else:
            raise ValidationError("数据导入仅支持 CSV / XLSX")
    except ValidationError:
        raise
    except Exception as exc:
        raise ValidationError(f"数据解析失败: {exc}")
    if df.empty:
        raise ValidationError("数据为空，无法分析")
    if df.shape[1] > 200:
        raise ValidationError("列数超过 200，超出比赛版处理能力")
    df.columns = [str(c).strip() for c in df.columns]
    if df.columns.duplicated().any():
        raise ValidationError("字段名去除首尾空格后重复，请为每列设置唯一名称")
    if len(df) > 200_000:
        raise ValidationError("数据超过 200000 行，请先筛选或聚合后导入")
    return df


def profile_dataframe(df: pd.DataFrame, sheet_names: list[str] | None = None, active_sheet: str | None = None) -> dict:
    df = df.copy()
    for col in df.select_dtypes(include=[np.number]).columns:
        df[col] = df[col].replace([np.inf, -np.inf], np.nan)
    fields = []
    for col in df.columns:
        s = df[col]
        numeric = pd.api.types.is_numeric_dtype(s)
        dtype = "numeric" if numeric else ("datetime" if pd.api.types.is_datetime64_any_dtype(s) else "text")
        fields.append({
            "name": col,
            "dtype": dtype,
            "missing": int(s.isna().sum()),
            "unique": int(s.nunique()),
            "sample": [None if pd.isna(v) else (v.item() if hasattr(v, "item") else v) for v in s.head(3).tolist()],
        })
    preview = df.head(PREVIEW_ROWS).where(pd.notna(df.head(PREVIEW_ROWS)), None)
    preview_rows = preview.astype(object).values.tolist()
    preview_rows = [[None if (isinstance(v, float) and np.isnan(v)) else v for v in row] for row in preview_rows]

    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    stats = {}
    if numeric_cols:
        for col in numeric_cols:
            values = df[col].dropna().to_numpy(dtype=float)
            scale = float(np.max(np.abs(values))) if len(values) else 1.0
            scale = scale or 1.0
            normalized = values / scale
            quartiles = np.quantile(normalized, [.25, .5, .75]) * scale if len(values) else [None] * 3
            stats[col] = {
                "count": len(values), "mean": round(float(normalized.mean() * scale), 4) if len(values) else None,
                "std": round(float(normalized.std(ddof=1) * scale), 4) if len(values) > 1 else None,
                "min": float(values.min()) if len(values) else None, "q25": quartiles[0], "median": quartiles[1],
                "q75": quartiles[2], "max": float(values.max()) if len(values) else None,
            }
    correlation = None
    if len(numeric_cols) >= 2:
        corr = df[numeric_cols].corr().round(4)
        correlation = {"fields": numeric_cols, "matrix": corr.where(pd.notna(corr), None).values.tolist()}
    histograms = {}
    for col in numeric_cols[:8]:
        values = df[col].dropna().values
        if len(values) == 0:
            continue
        scale = float(np.max(np.abs(values))) or 1.0
        if values.min() == values.max():
            value = float(values[0])
            counts = np.array([len(values)])
            pad = max(abs(value) * .05, .5)
            low, high = value - pad, value + pad
            edges = np.array([low if math.isfinite(low) else value, high if math.isfinite(high) else value])
        else:
            counts, edges = np.histogram(values / scale, bins=min(20, max(5, len(values) // 10)))
            edges = edges * scale
        histograms[col] = {"counts": counts.tolist(), "edges": [round(float(e), 4) for e in edges]}
    return json_safe({
        "sheet_names": sheet_names or [],
        "active_sheet": active_sheet,
        "row_count": int(df.shape[0]),
        "col_count": int(df.shape[1]),
        "fields": fields,
        "preview_columns": df.columns.tolist(),
        "preview_rows": preview_rows,
        "preview_row_limit": PREVIEW_ROWS,
        "total_missing": int(df.isna().sum().sum()),
        "numeric_stats": stats,
        "correlation": correlation,
        "histograms": histograms,
    })
