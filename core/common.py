from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, datetime
from io import BytesIO
from typing import Any

import numpy as np
import pandas as pd


@dataclass
class ProcessResult:
    raw_df: pd.DataFrame
    normalized_df: pd.DataFrame
    movements_df: pd.DataFrame
    summary_df: pd.DataFrame
    suggested_date: pd.Timestamp | None
    process_name: str



def canon(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value).strip().upper())



def make_unique_columns(columns: list[str]) -> list[str]:
    out: list[str] = []
    seen: dict[str, int] = {}
    for col in columns:
        col = str(col).strip()
        if col not in seen:
            seen[col] = 0
            out.append(col)
        else:
            seen[col] += 1
            out.append(f"{col}__dup{seen[col]}")
    return out



def find_col_exact(df: pd.DataFrame, target: str) -> str | None:
    target_c = canon(target)
    for col in df.columns:
        if canon(col) == target_c:
            return col
    return None



def find_col_contains(df: pd.DataFrame, target: str) -> str | None:
    target_c = canon(target)
    for col in df.columns:
        if target_c in canon(col):
            return col
    return None



def normalize_sku_series(series: pd.Series) -> pd.Series:
    series = series.astype(str).str.strip()
    series = series.str.replace(r"\.0$", "", regex=True)
    series = series.replace({"None": np.nan, "nan": np.nan, "NaN": np.nan, "": np.nan})
    return series



def to_int_clean(value: Any) -> int:
    if pd.isna(value):
        return 0
    try:
        return int(round(float(value)))
    except Exception:
        return 0



def safe_read_excel(file_bytes: bytes, sheet_name: int | str = 0) -> pd.DataFrame:
    buffer = BytesIO(file_bytes)
    df = pd.read_excel(buffer, sheet_name=sheet_name)
    df.columns = make_unique_columns([str(col).strip() for col in df.columns])
    return df



def parse_first_valid_date(series: pd.Series) -> pd.Timestamp | None:
    dates = pd.to_datetime(series, errors="coerce")
    dates = dates.dropna()
    if dates.empty:
        return None
    return pd.Timestamp(dates.iloc[0])



def ensure_timestamp(value: pd.Timestamp | datetime | date | None) -> pd.Timestamp | None:
    if value is None:
        return None
    return pd.Timestamp(value)



def format_header_date(value: pd.Timestamp | datetime | date | None) -> str:
    ts = ensure_timestamp(value)
    if ts is None:
        ts = pd.Timestamp(datetime.now())
    return ts.strftime("%d/%m/%Y")



def format_file_date(value: pd.Timestamp | datetime | date | None) -> str:
    ts = ensure_timestamp(value)
    if ts is None:
        ts = pd.Timestamp(datetime.now())
    return ts.strftime("%Y-%m-%d")



def dataframe_to_records_preview(df: pd.DataFrame, max_rows: int = 200) -> pd.DataFrame:
    if df.empty:
        return df.copy()
    return df.head(max_rows).copy()
