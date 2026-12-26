"""Foundational preprocessing and normalization helpers.

Designed as clean entry points for later dataset and API integration stages.
All functions gracefully handle empty DataFrames without generating fake records.
"""

from __future__ import annotations

import re

import numpy as np
import pandas as pd


def standardize_column_names(df: pd.DataFrame) -> pd.DataFrame:
    """Convert raw dataset column names to lowercase snake_case."""
    cleaned = df.copy()
    normalized = []
    for col in cleaned.columns:
        text = str(col).strip().lower()
        text = re.sub(r"[^a-z0-9]+", "_", text)
        text = re.sub(r"_+", "_", text).strip("_")
        normalized.append(text)
    cleaned.columns = normalized
    return cleaned


def apply_column_mapping(
    df: pd.DataFrame,
    mapping: dict[str, str],
) -> pd.DataFrame:
    """Rename incoming source columns into canonical schema column names."""
    return df.rename(columns=mapping)


def add_per_90_metric(
    df: pd.DataFrame,
    source_col: str,
    minutes_col: str = "minutes",
    target_col: str | None = None,
) -> pd.DataFrame:
    """Compute a per-90-minute rate column when valid minutes data is present."""
    if df.empty or source_col not in df.columns or minutes_col not in df.columns:
        return df.copy()

    result = df.copy()
    out_name = target_col or f"{source_col}_per_90"
    minutes = pd.to_numeric(result[minutes_col], errors="coerce")
    values = pd.to_numeric(result[source_col], errors="coerce")
    result[out_name] = np.where(minutes > 0, (values / minutes) * 90.0, np.nan)
    return result
