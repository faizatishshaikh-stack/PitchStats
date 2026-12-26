"""Reusable Pandas/NumPy calculations for Player Analytics.

Built strictly on verified local CSV snapshots (``players``, ``top_scorers``,
``top_assists``). Reuses ``split_single_season_anomalies`` from
``data_processing.analytics`` so single-season integrity rules stay unified.
Never converts missing values to zero.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from data_processing.analytics import (
    format_season_label,
    split_single_season_anomalies,
)


def enrich_players(players: pd.DataFrame) -> pd.DataFrame:
    """Add honest derived metrics (G+A, G/app, G/90, A/90) without imputing nulls."""
    if players is None or players.empty:
        return pd.DataFrame()

    df = players.copy()
    apps = pd.to_numeric(df["appearances"], errors="coerce")
    mins = pd.to_numeric(df["minutes"], errors="coerce")
    goals = pd.to_numeric(df["goals"], errors="coerce")
    assists = pd.to_numeric(df["assists"], errors="coerce")

    df["appearances"] = apps.astype("Int64")
    df["minutes"] = mins.astype("Int64")
    df["goals"] = goals.astype("Int64")
    df["assists"] = assists.astype("Int64")

    # Goal contributions only when BOTH goals and assists exist (do not coerce missing to 0)
    both_ga = goals.notna() & assists.notna()
    df["goal_contributions"] = pd.Series(pd.NA, index=df.index, dtype="Int64")
    df.loc[both_ga, "goal_contributions"] = (goals[both_ga] + assists[both_ga]).astype("Int64")

    valid_app = apps.notna() & (apps > 0) & goals.notna()
    df["goals_per_appearance"] = pd.Series(pd.NA, index=df.index, dtype="Float64")
    df.loc[valid_app, "goals_per_appearance"] = (goals[valid_app] / apps[valid_app]).round(2)

    valid_min_g = mins.notna() & (mins > 0) & goals.notna()
    df["goals_per_90"] = pd.Series(pd.NA, index=df.index, dtype="Float64")
    df.loc[valid_min_g, "goals_per_90"] = ((goals[valid_min_g] / mins[valid_min_g]) * 90.0).round(2)

    valid_min_a = mins.notna() & (mins > 0) & assists.notna()
    df["assists_per_90"] = pd.Series(pd.NA, index=df.index, dtype="Float64")
    df.loc[valid_min_a, "assists_per_90"] = ((assists[valid_min_a] / mins[valid_min_a]) * 90.0).round(2)

    # Normalize Forward/Attacker cleanly in a display helper column without overwriting raw position
    pos_series = df["position"].astype("string").fillna("Unknown")
    df["position_clean"] = pos_series
    df["has_played"] = apps.notna() & (apps > 0)

    return df


def filter_players(
    df: pd.DataFrame,
    club: str = "All Clubs",
    position: str = "All Positions",
    search_query: str = "",
    active_only: bool = False,
) -> pd.DataFrame:
    """Filter a player DataFrame by club, position, search text, and played status."""
    if df is None or df.empty:
        return pd.DataFrame()

    out = df.copy()
    if club and club != "All Clubs" and "team" in out.columns:
        out = out[out["team"] == club]
    if position and position != "All Positions" and "position" in out.columns:
        out = out[out["position"] == position]
    if active_only and "appearances" in out.columns:
        out = out[pd.to_numeric(out["appearances"], errors="coerce").fillna(0) > 0]

    q = search_query.strip().lower()
    if q:
        name_hit = out["player_name"].astype(str).str.lower().str.contains(q, na=False)
        team_hit = (
            out["team"].astype(str).str.lower().str.contains(q, na=False)
            if "team" in out.columns
            else pd.Series(False, index=out.index)
        )
        out = out[name_hit | team_hit]

    return out.reset_index(drop=True)


def sort_players(df: pd.DataFrame, sort_by: str = "goals") -> pd.DataFrame:
    """Sort player DataFrame placing missing values last."""
    if df is None or df.empty:
        return pd.DataFrame()
    valid_col = sort_by if sort_by in df.columns else "player_name"
    ascending = valid_col == "player_name"
    secondary = "minutes" if valid_col != "minutes" and "minutes" in df.columns else "player_name"
    return df.sort_values(
        [valid_col, secondary],
        ascending=[ascending, False if secondary == "minutes" else True],
        na_position="last",
    ).reset_index(drop=True)


def build_combined_rankings_pool(
    players: pd.DataFrame,
    top_scorers: pd.DataFrame,
    top_assists: pd.DataFrame,
    max_appearances: int = 38,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Combine valid single-season players from saved CSVs for cross-metric rankings.

    Deduplicates by ``player_id`` prioritizing the richest available row
    (``players.csv`` -> ``top_scorers.csv`` -> ``top_assists.csv``) and excludes
    anomalous ``> max_appearances`` rows transparently.
    """
    keep_cols = [
        "player_id",
        "player_name",
        "team_id",
        "team",
        "position",
        "appearances",
        "minutes",
        "goals",
        "assists",
        "shots",
        "shots_on_target",
        "key_passes",
        "pass_completion_pct",
        "rating",
        "source_dataset",
    ]
    flagged_frames: list[pd.DataFrame] = []
    valid_frames: list[pd.DataFrame] = []

    for label, raw_df in (
        ("players.csv", players),
        ("top_scorers.csv", top_scorers),
        ("top_assists.csv", top_assists),
    ):
        if raw_df is None or raw_df.empty:
            continue
        v_df, f_df = split_single_season_anomalies(raw_df, max_appearances=max_appearances)
        if not f_df.empty:
            f_copy = f_df.copy()
            f_copy["source_dataset"] = label
            flagged_frames.append(f_copy)
        if not v_df.empty:
            v_copy = v_df.copy()
            v_copy["source_dataset"] = label
            valid_frames.append(v_copy)

    if not valid_frames:
        return pd.DataFrame(columns=keep_cols), pd.DataFrame()

    normalized_parts = []
    for part in valid_frames:
        subset = pd.DataFrame()
        for col in keep_cols:
            subset[col] = part[col] if col in part.columns else pd.NA
        normalized_parts.append(subset)

    combined = pd.concat(normalized_parts, ignore_index=True)
    # Prefer rows with fewer nulls in key stats when deduplicating by player_id
    combined["_filled"] = combined[["appearances", "minutes", "goals", "assists", "position"]].notna().sum(axis=1)
    combined = (
        combined.sort_values(["player_id", "_filled"], ascending=[True, False])
        .drop_duplicates(subset=["player_id"], keep="first")
        .drop(columns=["_filled"])
        .reset_index(drop=True)
    )
    enriched = enrich_players(combined)
    flagged = pd.concat(flagged_frames, ignore_index=True) if flagged_frames else pd.DataFrame()
    return enriched, flagged


def compute_player_ranking(
    df: pd.DataFrame,
    metric: str,
    club: str = "All Clubs",
    position: str = "All Positions",
    min_appearances: int = 1,
    limit: int = 15,
) -> pd.DataFrame:
    """Filter and rank valid players on ``metric`` (dropping NaN on the target metric)."""
    if df is None or df.empty or metric not in df.columns:
        return pd.DataFrame()

    filtered = filter_players(df, club=club, position=position)
    if filtered.empty:
        return pd.DataFrame()

    apps = pd.to_numeric(filtered["appearances"], errors="coerce")
    if min_appearances > 0:
        filtered = filtered.loc[apps.notna() & (apps >= min_appearances)]

    vals = pd.to_numeric(filtered[metric], errors="coerce")
    filtered = filtered.loc[vals.notna()].copy()
    if filtered.empty:
        return pd.DataFrame()

    return (
        filtered.sort_values([metric, "minutes", "player_name"], ascending=[False, False, True], na_position="last")
        .head(limit)
        .reset_index(drop=True)
    )


def get_player_page_meta(players_df: pd.DataFrame, metadata: dict[str, Any] | None = None) -> dict[str, Any]:
    """Extract dynamic league/season label and pagination counts."""
    season_int: int | None = None
    league_name = "Premier League"
    if players_df is not None and not players_df.empty:
        s_vals = pd.to_numeric(players_df.get("season"), errors="coerce").dropna()
        if not s_vals.empty:
            season_int = int(s_vals.iloc[0])
        if "league" in players_df.columns:
            league_vals = players_df["league"].dropna()
            if not league_vals.empty:
                league_name = str(league_vals.iloc[0])
    if season_int is None and metadata:
        season_int = metadata.get("season")

    player_meta = ((metadata or {}).get("categories") or {}).get("players") or {}
    return {
        "league_name": league_name,
        "season_label": format_season_label(season_int),
        "retrieved_count": int(len(players_df)) if players_df is not None else 0,
        "paging_current": player_meta.get("paging_current"),
        "paging_total": player_meta.get("paging_total"),
    }
