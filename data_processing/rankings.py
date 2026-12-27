"""Reusable Pandas/NumPy calculations for Performance Rankings leaderboards.

Reuses ``split_single_season_anomalies``, ``enrich_players``,
``build_comparison_pool``, and ``filter_players`` so integrity rules remain
unified across PitchStats. Never coerces missing values to zero.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pandas as pd

from data_processing.analytics import format_season_label, split_single_season_anomalies
from data_processing.player_analytics import enrich_players, filter_players
from data_processing.player_comparison import build_comparison_pool


@dataclass(frozen=True)
class LeaderboardSpec:
    """Configuration describing one ranked leaderboard category."""

    key: str
    label: str
    source_key: str  # "scorers", "assists", "pool", "attacking", "players", "defense"
    metric_col: str
    metric_label: str
    value_fmt: str  # "int" or "float"
    default_min_apps: int
    description: str
    scope_note: str


LEADERBOARDS: tuple[LeaderboardSpec, ...] = (
    LeaderboardSpec(
        key="top_scorers",
        label="Top Goal Scorers",
        source_key="scorers",
        metric_col="goals",
        metric_label="Goals",
        value_fmt="int",
        default_min_apps=1,
        description="Premier League leading goalscorers with single-season appearance validation.",
        scope_note="Source: top_scorers.csv (league leaderboard · >38-app anomalies excluded)",
    ),
    LeaderboardSpec(
        key="most_assists",
        label="Most Assists",
        source_key="assists",
        metric_col="assists",
        metric_label="Assists",
        value_fmt="int",
        default_min_apps=1,
        description="Top assist providers ranked by recorded league assists and key passes.",
        scope_note="Source: top_assists.csv (league leaderboard)",
    ),
    LeaderboardSpec(
        key="goal_contributions",
        label="Highest Goal Contributions (G+A)",
        source_key="pool",
        metric_col="goal_contributions",
        metric_label="G+A",
        value_fmt="int",
        default_min_apps=1,
        description="Combined direct scoring output (goals + assists) where both values exist.",
        scope_note="Source: deduplicated union of cached single-season snapshots",
    ),
    LeaderboardSpec(
        key="goals_per_appearance",
        label="Best Goals-per-Appearance Ratio",
        source_key="pool",
        metric_col="goals_per_appearance",
        metric_label="Goals / App",
        value_fmt="float",
        default_min_apps=10,
        description="Scoring efficiency per match played, guarded by a minimum-appearance filter.",
        scope_note="Source: cached single-season pool (min-appearance filter recommended)",
    ),
    LeaderboardSpec(
        key="best_attacking",
        label="Best Attacking Performers",
        source_key="attacking",
        metric_col="attacking_index",
        metric_label="Attacking Index",
        value_fmt="float",
        default_min_apps=10,
        description=(
            "Transparent 0–100 composite index: 35% Goals + 25% Assists + 20% Shots on Target + 20% G+A/90 "
            "(each scaled to max among qualifying players)."
        ),
        scope_note="Source: qualifying cached single-season players with complete attacking inputs",
    ),
    LeaderboardSpec(
        key="most_appearances",
        label="Most Appearances",
        source_key="players",
        metric_col="appearances",
        metric_label="Appearances",
        value_fmt="int",
        default_min_apps=1,
        description="Players with the highest number of recorded league appearances in players.csv.",
        scope_note="Source: players.csv (40-player sample · 2 of 57 API pages)",
    ),
    LeaderboardSpec(
        key="most_minutes",
        label="Most Minutes Played",
        source_key="players",
        metric_col="minutes",
        metric_label="Minutes",
        value_fmt="int",
        default_min_apps=1,
        description="Players with the highest cumulative minutes played in players.csv.",
        scope_note="Source: players.csv (40-player sample · 2 of 57 API pages)",
    ),
    LeaderboardSpec(
        key="defensive_tackles",
        label="Defensive Leaders (Tackles)",
        source_key="defense",
        metric_col="tackles",
        metric_label="Tackles",
        value_fmt="int",
        default_min_apps=1,
        description="Players ranked by recorded tackles in players.csv (clearances are unavailable in API-Football).",
        scope_note="Source: players.csv partial sample (22 players with recorded tackles · 2 of 57 API pages)",
    ),
)

LEADERBOARD_BY_LABEL: dict[str, LeaderboardSpec] = {spec.label: spec for spec in LEADERBOARDS}


def compute_attacking_index(df: pd.DataFrame, min_appearances: int = 10) -> pd.DataFrame:
    """Compute a transparent 0–100 composite attacking index strictly on valid rows."""
    if df is None or df.empty:
        return pd.DataFrame()

    required = ["goals", "assists", "shots_on_target", "minutes", "appearances"]
    if any(col not in df.columns for col in required):
        return pd.DataFrame()

    work = df.copy()
    for col in required:
        work[col] = pd.to_numeric(work[col], errors="coerce")

    # Require non-null inputs, positive minutes, and minimum appearances
    mask = (
        work["goals"].notna()
        & work["assists"].notna()
        & work["shots_on_target"].notna()
        & work["minutes"].notna()
        & (work["minutes"] > 0)
        & work["appearances"].notna()
        & (work["appearances"] >= min_appearances)
    )
    qual = work.loc[mask].copy()
    if qual.empty:
        return pd.DataFrame()

    qual["ga_per_90"] = ((qual["goals"] + qual["assists"]) / qual["minutes"]) * 90.0

    def _norm(series: pd.Series) -> pd.Series:
        max_v = float(series.max())
        return (series / max_v) * 100.0 if max_v > 0 else pd.Series(0.0, index=series.index)

    qual["attacking_index"] = (
        0.35 * _norm(qual["goals"])
        + 0.25 * _norm(qual["assists"])
        + 0.20 * _norm(qual["shots_on_target"])
        + 0.20 * _norm(qual["ga_per_90"])
    ).round(1)
    qual["ga_per_90"] = qual["ga_per_90"].round(2)
    return qual.sort_values("attacking_index", ascending=False).reset_index(drop=True)


def build_rankings_sources(
    players: pd.DataFrame,
    top_scorers: pd.DataFrame,
    top_assists: pd.DataFrame,
    max_appearances: int = 38,
) -> dict[str, Any]:
    """Prepare all deduplicated, anomaly-free source frames for Performance Rankings."""
    scorers_valid, _ = split_single_season_anomalies(top_scorers, max_appearances=max_appearances)
    assists_valid, _ = split_single_season_anomalies(top_assists, max_appearances=max_appearances)
    pool, flagged = build_comparison_pool(
        players=players,
        top_scorers=top_scorers,
        top_assists=top_assists,
        max_appearances=max_appearances,
    )
    players_enriched = enrich_players(players)
    defense_df = (
        players_enriched.loc[players_enriched["tackles"].notna()].copy()
        if not players_enriched.empty and "tackles" in players_enriched.columns
        else pd.DataFrame()
    )

    return {
        "scorers": enrich_players(scorers_valid),
        "assists": enrich_players(assists_valid),
        "pool": pool,
        "players": players_enriched,
        "defense": defense_df,
        "flagged": flagged,
    }


def compute_ranked_table(
    sources: dict[str, Any],
    spec: LeaderboardSpec,
    club: str = "All Clubs",
    position: str = "All Positions",
    min_appearances: int = 1,
    sort_mode: str = "Highest First",
    limit: int = 20,
) -> pd.DataFrame:
    """Filter, score (for attacking index), sort, and cap a leaderboard DataFrame."""
    if spec.source_key == "attacking":
        # Compute index across qualifying club/position pool for fair comparisons
        base_pool = filter_players(sources["pool"], club=club, position=position)
        df = compute_attacking_index(base_pool, min_appearances=min_appearances)
    else:
        raw = sources.get(spec.source_key, pd.DataFrame())
        if raw is None or raw.empty:
            return pd.DataFrame()
        df = filter_players(raw, club=club, position=position)
        if min_appearances > 0 and "appearances" in df.columns:
            apps = pd.to_numeric(df["appearances"], errors="coerce")
            df = df.loc[apps.notna() & (apps >= min_appearances)]
        if spec.metric_col in df.columns:
            vals = pd.to_numeric(df[spec.metric_col], errors="coerce")
            df = df.loc[vals.notna()].copy()

    if df.empty:
        return pd.DataFrame()

    # Always assign true metric rank descending first
    df = df.sort_values(
        [spec.metric_col, "minutes", "player_name"],
        ascending=[False, False, True],
        na_position="last",
    ).reset_index(drop=True)
    df["board_rank"] = pd.Series(range(1, len(df) + 1), dtype="Int64")

    # Apply requested display sort order
    if sort_mode == "Lowest First":
        df = df.sort_values([spec.metric_col, "player_name"], ascending=[True, True], na_position="last")
    elif sort_mode == "Alphabetical":
        df = df.sort_values(["player_name"], ascending=[True], na_position="last")
    elif sort_mode == "Minutes Played" and "minutes" in df.columns:
        df = df.sort_values(["minutes", spec.metric_col], ascending=[False, False], na_position="last")

    return df.head(limit).reset_index(drop=True)


def get_rankings_meta(metadata: dict[str, Any] | None, fallback_season: int) -> dict[str, Any]:
    season_val = (metadata or {}).get("season") or fallback_season
    league_name = ((metadata or {}).get("coverage") or {}).get("league_name") or "Premier League"
    player_meta = ((metadata or {}).get("categories") or {}).get("players") or {}
    return {
        "league_name": league_name,
        "season_label": format_season_label(season_val),
        "paging_current": player_meta.get("paging_current"),
        "paging_total": player_meta.get("paging_total"),
    }
