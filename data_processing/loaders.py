"""CSV and Excel dataset discovery and cached loading utilities."""

from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

from config.settings import RAW_DATA_DIR, SUPPORTED_FILE_EXTENSIONS, get_dataset_cache_ttl


@dataclass(frozen=True)
class LocalDatasetInfo:
    """Metadata describing a dataset file located inside ``data/raw/``."""

    name: str
    path: Path
    extension: str
    size_bytes: int


def discover_local_datasets(directory: Path | None = None) -> list[LocalDatasetInfo]:
    """Scan the raw data folder for supported CSV/Excel files."""
    target_dir = directory or RAW_DATA_DIR
    if not target_dir.exists():
        return []

    files: list[LocalDatasetInfo] = []
    for entry in sorted(target_dir.iterdir()):
        if entry.is_file() and entry.suffix.lower() in SUPPORTED_FILE_EXTENSIONS:
            files.append(
                LocalDatasetInfo(
                    name=entry.name,
                    path=entry,
                    extension=entry.suffix.lower(),
                    size_bytes=entry.stat().st_size,
                )
            )
    return files


@st.cache_data(ttl=get_dataset_cache_ttl(), show_spinner=False)
def load_dataset_file(file_path: str, sheet_name: str | int = 0) -> pd.DataFrame:
    """Load a CSV or Excel dataset from disk with Streamlit data caching."""
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Dataset file not found: {path}")

    suffix = path.suffix.lower()
    if suffix == ".csv":
        return pd.read_csv(path)
    if suffix in (".xlsx", ".xls"):
        return pd.read_excel(path, sheet_name=sheet_name)
    raise ValueError(f"Unsupported file format: {suffix}")


def load_uploaded_dataset(
    uploaded_file: Any,
    sheet_name: str | int = 0,
) -> pd.DataFrame:
    """Read a Streamlit UploadedFile (CSV or Excel) into a DataFrame."""
    name = str(getattr(uploaded_file, "name", "")).lower()
    payload = uploaded_file.getvalue()
    buffer = BytesIO(payload)

    if name.endswith(".csv"):
        return pd.read_csv(buffer)
    if name.endswith((".xlsx", ".xls")):
        return pd.read_excel(buffer, sheet_name=sheet_name)
    raise ValueError(f"Unsupported upload format for '{name}'. Use CSV or Excel.")
