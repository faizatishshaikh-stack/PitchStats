"""Reusable Pandas/NumPy helpers for side-by-side Player Comparison.

Reuses ``split_single_season_anomalies`` and ``enrich_players`` so integrity
rules remain unified across the app. Never coerces missing values to zero and
only compares metrics where BOTH selected players hold valid values.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pandas as pd

from data_processing.analytics import split_single_season_anomalies
from data_processing.player_analytics import enrich_players


@dataclass(frozen=True)
class MetricSpec:
    """Metadata describing one comparable player statistic."""

    key: str
    label: str
    group: str  # "Attacking", "Passing", "Defensive"
    fmt: str = "int"  # "int", "float", "pct"
    radar_eligible: bool = True


COMPARISON_METRICS: tuple[MetricSpec, ...] = (
    # Attacking
    MetricSpec("goals", "Goals", "Attacking", "int", True),
    MetricSpec("assists", "Assists", "Attacking", "int", True),
    MetricSpec("goal_contributions", "Goal Contributions (G+A)", "Attacking", "int", False),
    MetricSpec("shots", "Shots", "Attacking", "int", True),
    MetricSpec("shots_on_target", "Shots on Target", "Attacking", "int", True),
    MetricSpec("goals_per_appearance", "Goals / Appearance", "Attacking", "float", True),
    MetricSpec("goals_per_90", "Goals / 90", "Attacking", "float", False),
    # Passing
    MetricSpec("passes_total", "Total Passes", "Passing", "int", True),
    MetricSpec("key_passes", "Key Passes", "Passing", "int", True),
    MetricSpec("pass_completion_pct", "Passing Accuracy", "Passing", "pct", True),
    MetricSpec("assists_per_90", "Assists / 90", "Passing", "float", False),
    # Defensive (Clearances intentionally not listed as numeric — absent in API-Football)
    MetricSpec("tackles", "Tackles", "Defensive", "int", True),
    MetricSpec("interceptions", "Interceptions", "Defensive", "int", True),
    MetricSpec("blocks", "Blocks", "Defensive", "int", True),
)

_POOL_COLUMNS: tuple[str, ...] = (
    "player_id",
    "player_name",
    "team_id",
    "team",
    "position",
    "age",
    "nationality",
    "height",
    "appearances",
    "minutes",
    "rating",
    "goals",
    "assists",
    "shots",
    "shots_on_target",
    "passes_total",
    "key_passes",
    "pass_completion_pct",
    "tackles",
    "interceptions",
    "blocks",
    "yellow_cards",
    "red_cards",
    "source_dataset",
)


def build_comparison_pool(
    players: pd.DataFrame,
    top_scorers: pd.DataFrame,
    top_assists: pd.DataFrame,
    max_appearances: int = 38,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Assemble deduplicated single-season player pool with all available stat columns."""
    valid_parts: list[pd.DataFrame] = []
    flagged_parts: list[pd.DataFrame] = []

    for src_label, raw_df in (
        ("players.csv", players),
        ("top_scorers.csv", top_scorers),
        ("top_assists.csv", top_assists),
    ):
        if raw_df is None or raw_df.empty:
            continue
        valid_df, flagged_df = split_single_season_anomalies(raw_df, max_appearances=max_appearances)
        if not flagged_df.empty:
            fc = flagged_df.copy()
            fc["source_dataset"] = src_label
            flagged_parts.append(fc)
        if not valid_df.empty:
            vc = valid_df.copy()
            vc["source_dataset"] = src_label
            normalized = pd.DataFrame()
            for col in _POOL_COLUMNS:
                normalized[col] = vc[col] if col in vc.columns else pd.NA
            valid_parts.append(normalized)

    if not valid_parts:
        return pd.DataFrame(columns=list(_POOL_COLUMNS)), pd.DataFrame()

    combined = pd.concat(valid_parts, ignore_index=True)
    # Count filled stat fields per row so deduplication keeps the richest profile
    stat_cols = [m.key for m in COMPARISON_METRICS if m.key in combined.columns]
    combined["_filled"] = combined[stat_cols + ["appearances", "minutes"]].notna().sum(axis=1)
    deduped = (
        combined.sort_values(["player_id", "_filled"], ascending=[True, False])
        .drop_duplicates(subset=["player_id"], keep="first")
        .drop(columns=["_filled"])
        .reset_index(drop=True)
    )

    enriched = enrich_players(deduped)
    # Sort so active players with richest data appear first in dropdowns
    enriched["_active"] = enriched["appearances"].notna() & (enriched["appearances"] > 0)
    enriched["_ga_sort"] = pd.to_numeric(enriched["goal_contributions"], errors="coerce").fillna(-1)
    enriched = (
        enriched.sort_values(
            ["_active", "_ga_sort", "minutes", "player_name"],
            ascending=[False, False, False, True],
            na_position="last",
        )
        .drop(columns=["_active", "_ga_sort"])
        .reset_index(drop=True)
    )

    flagged = (
        pd.concat(flagged_parts, ignore_index=True).drop_duplicates(subset=["player_id"])
        if flagged_parts
        else pd.DataFrame()
    )
    return enriched, flagged


def format_player_option(row: pd.Series) -> str:
    """Human-readable searchable dropdown label for one player row."""
    name = str(row["player_name"])
    team = str(row["team"]) if pd.notna(row.get("team")) else "Unknown Club"
    pos = str(row["position"]) if pd.notna(row.get("position")) else "N/A"
    return f"{name} — {team} ({pos})"


def format_metric_value(value: Any, fmt: str) -> str:
    """Format a metric value honestly (``N/A`` when missing)."""
    if value is None or pd.isna(value):
        return "N/A"
    if fmt == "int":
        return f"{int(round(float(value)))}"
    if fmt == "pct":
        return f"{float(value):.1f}%"
    return f"{float(value):.2f}"


def get_comparable_metrics(
    player_a: dict[str, Any],
    player_b: dict[str, Any],
) -> tuple[list[dict[str, Any]], list[str]]:
    """Return ``(comparable_records, unavailable_labels)`` for a player pair.

    A metric is comparable strictly when BOTH players have non-null numeric values.
    """
    comparable: list[dict[str, Any]] = []
    unavailable: list[str] = []

    for spec in COMPARISON_METRICS:
        va = player_a.get(spec.key)
        vb = player_b.get(spec.key)
        if va is None or vb is None or pd.isna(va) or pd.isna(vb):
            unavailable.append(spec.label)
            continue

        fa = float(va)
        fb = float(vb)
        if fa > fb:
            leader = "A"
        elif fb > fa:
            leader = "B"
        else:
            leader = "Tie"

        comparable.append(
            {
                "key": spec.key,
                "label": spec.label,
                "group": spec.group,
                "fmt": spec.fmt,
                "radar_eligible": spec.radar_eligible,
                "val_a": fa,
                "val_b": fb,
                "diff": fa - fb,
                "leader": leader,
            }
        )

    return comparable, unavailable


def compute_radar_scaling(
    pool_df: pd.DataFrame,
    comparable_metrics: list[dict[str, Any]],
    max_axes: int = 7,
) -> list[dict[str, Any]]:
    """Scale eligible comparable metrics 0–100 relative to cached pool maxima."""
    candidates = [m for m in comparable_metrics if m["radar_eligible"]]
    radar_rows: list[dict[str, Any]] = []

    for m in candidates:
        key = m["key"]
        if key not in pool_df.columns:
            continue
        series = pd.to_numeric(pool_df[key], errors="coerce").dropna()
        if series.empty:
            continue
        max_val = float(series.max())
        if max_val <= 0:
            continue
        # Skip metrics where both players are zero
        if m["val_a"] == 0 and m["val_b"] == 0:
            continue
        radar_rows.append(
            {
                "label": m["label"],
                "raw_a": m["val_a"],
                "raw_b": m["val_b"],
                "fmt": m["fmt"],
                "scaled_a": round(min(100.0, (m["val_a"] / max_val) * 100.0), 1),
                "scaled_b": round(min(100.0, (m["val_b"] / max_val) * 100.0), 1),
                "pool_max": max_val,
            }
        )
        if len(radar_rows) >= max_axes:
            break

    return radar_rows
