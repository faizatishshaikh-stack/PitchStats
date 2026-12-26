"""Reusable cleaning, dtype normalization, and deduplication pipelines.

Converts mapped API-Football (and future CSV/Excel) DataFrames into analysis-ready
Pandas DataFrames while preserving honest missing values (``pd.NA`` / ``NaN`` /
``NaT``) instead of inventing defaults for unavailable statistics.
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np
import pandas as pd

from data_processing.schemas import empty_frame


def _strip_string_columns(df: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    for col in columns:
        if col in df.columns:
            series = df[col].astype("string").str.strip()
            df[col] = series.replace("", pd.NA)
    return df


def _to_nullable_int(df: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    for col in columns:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").round().astype("Int64")
    return df


def _to_float(df: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    for col in columns:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").astype("Float64")
    return df


def _to_nullable_bool(df: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    for col in columns:
        if col in df.columns:
            df[col] = df[col].astype("boolean")
    return df


def _deduplicate(df: pd.DataFrame, subset: list[str]) -> pd.DataFrame:
    valid_keys = [col for col in subset if col in df.columns]
    if not valid_keys or df.empty:
        return df
    return df.drop_duplicates(subset=valid_keys, keep="last").reset_index(drop=True)


def clean_standings(df: pd.DataFrame) -> pd.DataFrame:
    """Clean league standings DataFrame and sort by rank ascending."""
    if df is None or df.empty:
        return empty_frame("standings")

    out = df.copy()
    out = _strip_string_columns(
        out,
        ["team", "league", "group", "form", "status", "description", "logo_url", "source"],
    )
    out = _to_nullable_int(
        out,
        [
            "rank",
            "team_id",
            "league_id",
            "season",
            "matches_played",
            "wins",
            "draws",
            "losses",
            "goals_for",
            "goals_against",
            "goal_difference",
            "points",
            "home_played",
            "home_wins",
            "home_draws",
            "home_losses",
            "home_goals_for",
            "home_goals_against",
            "away_played",
            "away_wins",
            "away_draws",
            "away_losses",
            "away_goals_for",
            "away_goals_against",
        ],
    )
    out = _to_float(out, ["points_per_match"])

    # Recompute derived fields only when valid source inputs are present.
    valid_ppm = out["matches_played"].notna() & (out["matches_played"] > 0) & out["points"].notna()
    out.loc[valid_ppm, "points_per_match"] = (
        out.loc[valid_ppm, "points"].astype("Float64")
        / out.loc[valid_ppm, "matches_played"].astype("Float64")
    ).round(2)

    if "updated_at" in out.columns:
        out["updated_at"] = pd.to_datetime(out["updated_at"], errors="coerce", utc=True)

    out = _deduplicate(out, ["league_id", "season", "group", "team_id"])
    sort_cols = [c for c in ["rank", "team"] if c in out.columns]
    if sort_cols:
        out = out.sort_values(sort_cols, na_position="last").reset_index(drop=True)
    return out


def clean_team_profiles(df: pd.DataFrame) -> pd.DataFrame:
    """Clean club metadata & venue profiles DataFrame."""
    if df is None or df.empty:
        return empty_frame("team_profiles")

    out = df.copy()
    out = _strip_string_columns(
        out,
        [
            "team",
            "code",
            "country",
            "venue_name",
            "venue_city",
            "venue_address",
            "venue_surface",
            "logo_url",
            "source",
        ],
    )
    out = _to_nullable_int(
        out, ["team_id", "founded", "league_id", "season", "venue_id", "venue_capacity"]
    )
    out = _to_nullable_bool(out, ["is_national"])
    out = _deduplicate(out, ["team_id", "league_id", "season"])
    if "team" in out.columns:
        out = out.sort_values("team", na_position="last").reset_index(drop=True)
    return out


def clean_players(df: pd.DataFrame) -> pd.DataFrame:
    """Clean player profiles & season statistics DataFrame."""
    if df is None or df.empty:
        return empty_frame("players")

    out = df.copy()
    out = _strip_string_columns(
        out,
        [
            "player_name",
            "firstname",
            "lastname",
            "team",
            "league",
            "position",
            "nationality",
            "height",
            "weight",
            "photo_url",
            "source",
        ],
    )
    out = _to_nullable_int(
        out,
        [
            "player_id",
            "team_id",
            "league_id",
            "season",
            "age",
            "appearances",
            "lineups",
            "minutes",
            "goals",
            "assists",
            "shots",
            "shots_on_target",
            "passes_total",
            "key_passes",
            "tackles",
            "blocks",
            "interceptions",
            "duels_total",
            "duels_won",
            "dribbles_attempts",
            "dribbles_success",
            "fouls_drawn",
            "fouls_committed",
            "yellow_cards",
            "yellow_red_cards",
            "red_cards",
            "penalties_scored",
            "penalties_missed",
        ],
    )
    out = _to_float(out, ["rating", "xg", "xa", "pass_completion_pct"])
    out = _to_nullable_bool(out, ["injured"])

    # Normalize pass completion strictly inside [0, 100]; out-of-range values become missing.
    if "pass_completion_pct" in out.columns:
        invalid_pct = (out["pass_completion_pct"] < 0) | (out["pass_completion_pct"] > 100)
        out.loc[invalid_pct.fillna(False), "pass_completion_pct"] = pd.NA

    out = _deduplicate(out, ["player_id", "team_id", "league_id", "season"])
    sort_cols = [c for c in ["team", "player_name"] if c in out.columns]
    if sort_cols:
        out = out.sort_values(sort_cols, na_position="last").reset_index(drop=True)
    return out


def clean_top_scorers(df: pd.DataFrame) -> pd.DataFrame:
    """Clean top goalscorers leaderboard and safely recompute goals_per_90."""
    if df is None or df.empty:
        return empty_frame("top_scorers")

    out = df.copy()
    out = _strip_string_columns(
        out, ["player_name", "team", "league", "position", "photo_url", "source"]
    )
    out = _to_nullable_int(
        out,
        [
            "rank",
            "player_id",
            "team_id",
            "league_id",
            "season",
            "appearances",
            "minutes",
            "goals",
            "penalties_scored",
            "assists",
            "shots",
            "shots_on_target",
        ],
    )
    out = _to_float(out, ["goals_per_90", "rating"])

    valid_rate = out["minutes"].notna() & (out["minutes"] > 0) & out["goals"].notna()
    out["goals_per_90"] = pd.Series(pd.NA, index=out.index, dtype="Float64")
    out.loc[valid_rate, "goals_per_90"] = (
        (out.loc[valid_rate, "goals"].astype("Float64") / out.loc[valid_rate, "minutes"].astype("Float64"))
        * 90.0
    ).round(2)

    out = _deduplicate(out, ["player_id", "team_id", "league_id", "season"])
    if "goals" in out.columns:
        out = out.sort_values(
            ["goals", "minutes", "player_name"],
            ascending=[False, True, True],
            na_position="last",
        ).reset_index(drop=True)
        out["rank"] = pd.Series(np.arange(1, len(out) + 1), dtype="Int64")
    return out


def clean_top_assists(df: pd.DataFrame) -> pd.DataFrame:
    """Clean top assists leaderboard and safely recompute assists_per_90."""
    if df is None or df.empty:
        return empty_frame("top_assists")

    out = df.copy()
    out = _strip_string_columns(
        out, ["player_name", "team", "league", "position", "photo_url", "source"]
    )
    out = _to_nullable_int(
        out,
        [
            "rank",
            "player_id",
            "team_id",
            "league_id",
            "season",
            "appearances",
            "minutes",
            "assists",
            "key_passes",
            "passes_total",
            "goals",
        ],
    )
    out = _to_float(out, ["pass_completion_pct", "assists_per_90", "rating"])

    valid_rate = out["minutes"].notna() & (out["minutes"] > 0) & out["assists"].notna()
    out["assists_per_90"] = pd.Series(pd.NA, index=out.index, dtype="Float64")
    out.loc[valid_rate, "assists_per_90"] = (
        (out.loc[valid_rate, "assists"].astype("Float64") / out.loc[valid_rate, "minutes"].astype("Float64"))
        * 90.0
    ).round(2)

    out = _deduplicate(out, ["player_id", "team_id", "league_id", "season"])
    if "assists" in out.columns:
        out = out.sort_values(
            ["assists", "key_passes", "player_name"],
            ascending=[False, False, True],
            na_position="last",
        ).reset_index(drop=True)
        out["rank"] = pd.Series(np.arange(1, len(out) + 1), dtype="Int64")
    return out


def clean_fixtures(df: pd.DataFrame) -> pd.DataFrame:
    """Clean fixtures and match results DataFrame sorted chronologically."""
    if df is None or df.empty:
        return empty_frame("fixtures")

    out = df.copy()
    out = _strip_string_columns(
        out,
        [
            "league",
            "round",
            "status_short",
            "status_long",
            "home_team",
            "away_team",
            "referee",
            "venue",
            "venue_city",
            "source",
        ],
    )
    out = _to_nullable_int(
        out,
        [
            "match_id",
            "timestamp",
            "league_id",
            "season",
            "matchday",
            "elapsed",
            "home_team_id",
            "away_team_id",
            "home_goals",
            "away_goals",
            "halftime_home",
            "halftime_away",
            "fulltime_home",
            "fulltime_away",
        ],
    )
    out = _to_nullable_bool(out, ["is_finished", "home_winner", "away_winner"])

    if "date" in out.columns:
        out["date"] = pd.to_datetime(out["date"], errors="coerce", utc=True)

    out = _deduplicate(out, ["match_id"])
    sort_cols = [c for c in ["date", "match_id"] if c in out.columns]
    if sort_cols:
        out = out.sort_values(sort_cols, na_position="last").reset_index(drop=True)
    return out


CLEANER_REGISTRY: dict[str, Callable[[pd.DataFrame], pd.DataFrame]] = {
    "standings": clean_standings,
    "team_profiles": clean_team_profiles,
    "players": clean_players,
    "top_scorers": clean_top_scorers,
    "top_assists": clean_top_assists,
    "fixtures": clean_fixtures,
}


def clean_dataset(schema_name: str, df: pd.DataFrame) -> pd.DataFrame:
    """Dispatch cleaning for a registered canonical schema."""
    cleaner = CLEANER_REGISTRY.get(schema_name)
    if cleaner is None:
        return df.copy() if df is not None else pd.DataFrame()
    return cleaner(df)
