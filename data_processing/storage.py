"""Persistent local storage for cleaned, validated football datasets.

Snapshots are written under ``data/processed/league_<league_id>_season_<season>/``
(gitignored) so all Streamlit views can reuse real data across app restarts
without repeatedly consuming API-Football's daily request quota.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

from config.settings import PROCESSED_DATA_DIR, get_dataset_cache_ttl, load_api_settings
from data_processing.cleaning import clean_dataset
from data_processing.schemas import empty_frame

DATASET_NAMES: tuple[str, ...] = (
    "standings",
    "team_profiles",
    "players",
    "top_scorers",
    "top_assists",
    "fixtures",
)


def _resolve_target(
    league_id: int | None = None,
    season: int | None = None,
) -> tuple[int, int]:
    cfg = load_api_settings()
    return (
        league_id if league_id is not None else cfg.default_league_id,
        season if season is not None else cfg.default_season,
    )


def get_snapshot_dir(
    league_id: int | None = None,
    season: int | None = None,
) -> Path:
    """Return the processed snapshot directory path for a league and season."""
    lid, yr = _resolve_target(league_id, season)
    return PROCESSED_DATA_DIR / f"league_{lid}_season_{yr}"


def _dataset_file(snapshot_dir: Path, dataset_name: str) -> Path:
    return snapshot_dir / f"{dataset_name}.csv"


def _metadata_file(snapshot_dir: Path) -> Path:
    return snapshot_dir / "metadata.json"


def save_dataset(
    dataset_name: str,
    df: pd.DataFrame,
    league_id: int | None = None,
    season: int | None = None,
) -> Path:
    """Persist one cleaned DataFrame to CSV inside the snapshot folder."""
    snapshot_dir = get_snapshot_dir(league_id, season)
    snapshot_dir.mkdir(parents=True, exist_ok=True)
    path = _dataset_file(snapshot_dir, dataset_name)
    df.to_csv(path, index=False)
    return path


def save_metadata(
    metadata: dict[str, Any],
    league_id: int | None = None,
    season: int | None = None,
) -> Path:
    """Persist snapshot provenance, validation summary, and quota metadata."""
    snapshot_dir = get_snapshot_dir(league_id, season)
    snapshot_dir.mkdir(parents=True, exist_ok=True)
    payload = dict(metadata)
    payload["saved_at_utc"] = datetime.now(timezone.utc).isoformat()
    path = _metadata_file(snapshot_dir)
    path.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")
    return path


@st.cache_data(ttl=get_dataset_cache_ttl(), show_spinner=False)
def _read_metadata_json_cached(file_path: str, mtime_ns: int) -> dict[str, Any] | None:
    _ = mtime_ns
    try:
        return json.loads(Path(file_path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def load_metadata(
    league_id: int | None = None,
    season: int | None = None,
) -> dict[str, Any] | None:
    """Read snapshot ``metadata.json`` via Streamlit cache invalidated on file mtime."""
    path = _metadata_file(get_snapshot_dir(league_id, season))
    if not path.exists():
        return None
    try:
        return _read_metadata_json_cached(str(path), path.stat().st_mtime_ns)
    except OSError:
        return None


def dataset_exists(
    dataset_name: str,
    league_id: int | None = None,
    season: int | None = None,
) -> bool:
    """Check whether a saved CSV snapshot exists for ``dataset_name``."""
    return _dataset_file(get_snapshot_dir(league_id, season), dataset_name).exists()


@st.cache_data(ttl=get_dataset_cache_ttl(), show_spinner=False)
def _read_snapshot_csv_cached(file_path: str, mtime_ns: int, dataset_name: str) -> pd.DataFrame:
    # `mtime_ns` invalidates the cache automatically when the file is refreshed.
    _ = mtime_ns
    raw_df = pd.read_csv(file_path)
    return clean_dataset(dataset_name, raw_df)


def load_processed_dataset(
    dataset_name: str,
    league_id: int | None = None,
    season: int | None = None,
) -> pd.DataFrame:
    """Load a saved cleaned DataFrame via Streamlit cache, or an empty typed frame."""
    path = _dataset_file(get_snapshot_dir(league_id, season), dataset_name)
    if not path.exists():
        return empty_frame(dataset_name)
    try:
        return _read_snapshot_csv_cached(str(path), path.stat().st_mtime_ns, dataset_name)
    except Exception:
        return empty_frame(dataset_name)


def load_all_processed_datasets(
    league_id: int | None = None,
    season: int | None = None,
) -> dict[str, pd.DataFrame]:
    """Load all canonical datasets from disk (returning empty frames where missing)."""
    return {
        name: load_processed_dataset(name, league_id=league_id, season=season)
        for name in DATASET_NAMES
    }
