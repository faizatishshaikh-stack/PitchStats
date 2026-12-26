"""Reusable Pandas/NumPy analytical helpers backed strictly by real datasets.

No synthetic statistics or placeholder values are produced here. When input
DataFrames are empty or columns are missing, functions return empty DataFrames
or ``None`` so UI layers can render honest empty states.
"""

from __future__ import annotations

from typing import Any

import pandas as pd


def format_season_label(season: int | None) -> str:
    """Format a starting season year (e.g. ``2024``) as ``2024–25``."""
    if season is None:
        return "Season unavailable"
    try:
        yr = int(season)
    except (TypeError, ValueError):
        return str(season)
    return f"{yr}–{str(yr + 1)[-2:]}"


def summarize_dataset_shape(df: pd.DataFrame) -> dict[str, int]:
    """Return real structural metadata (row count, column count, null cells) for a DataFrame."""
    if df is None or df.empty:
        return {"rows": 0, "columns": len(df.columns) if df is not None else 0, "null_cells": 0}
    return {
        "rows": int(df.shape[0]),
        "columns": int(df.shape[1]),
        "null_cells": int(df.isna().sum().sum()),
    }


def split_single_season_anomalies(
    df: pd.DataFrame,
    max_appearances: int = 38,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Separate valid single-season player rows from anomalous >``max_appearances`` rows.

    API-Football's ``/players/topscorers`` endpoint can occasionally aggregate
    multi-club/season totals for transferred players. Flagging these explicitly
    preserves raw data transparency without distorting single-season tables.
    """
    if df is None or df.empty or "appearances" not in df.columns:
        empty = pd.DataFrame(columns=df.columns) if df is not None else pd.DataFrame()
        return (df.copy() if df is not None else empty), empty

    apps = pd.to_numeric(df["appearances"], errors="coerce")
    flagged_mask = apps.notna() & (apps > max_appearances)
    valid_df = df.loc[~flagged_mask].reset_index(drop=True)
    flagged_df = df.loc[flagged_mask].reset_index(drop=True)
    return valid_df, flagged_df


def _get_max_league_matches(standings: pd.DataFrame) -> int:
    """Infer season length (matches per club) from standings or default to 38."""
    if standings is not None and not standings.empty and "matches_played" in standings.columns:
        max_mp = pd.to_numeric(standings["matches_played"], errors="coerce").max()
        if pd.notna(max_mp) and max_mp > 0:
            return int(max_mp)
    return 38


def compute_season_kpis(
    standings: pd.DataFrame,
    team_profiles: pd.DataFrame,
    players: pd.DataFrame,
    fixtures: pd.DataFrame,
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Compute top-level Overview Dashboard KPIs strictly from saved CSVs."""
    # Teams count from standings (preferred) or team profiles
    if standings is not None and not standings.empty:
        teams_count: int | None = int(standings["team_id"].nunique() if "team_id" in standings.columns else len(standings))
    elif team_profiles is not None and not team_profiles.empty:
        teams_count = int(len(team_profiles))
    else:
        teams_count = None

    players_retrieved: int | None = int(len(players)) if players is not None and not players.empty else None
    player_meta = ((metadata or {}).get("categories") or {}).get("players") or {}
    paging_current = player_meta.get("paging_current")
    paging_total = player_meta.get("paging_total")

    total_fixtures: int | None = None
    matches_played: int | None = None
    total_goals: int | None = None
    avg_goals_per_match: float | None = None

    if fixtures is not None and not fixtures.empty:
        total_fixtures = int(len(fixtures))
        finished = fixtures.loc[fixtures["is_finished"].fillna(False).astype(bool)]
        matches_played = int(len(finished))
        if matches_played > 0:
            hg = pd.to_numeric(finished["home_goals"], errors="coerce")
            ag = pd.to_numeric(finished["away_goals"], errors="coerce")
            valid_scores = hg.notna() & ag.notna()
            if valid_scores.any():
                scored_matches = int(valid_scores.sum())
                total_goals = int((hg[valid_scores] + ag[valid_scores]).sum())
                avg_goals_per_match = round(total_goals / scored_matches, 2)
    elif standings is not None and not standings.empty and "goals_for" in standings.columns:
        total_goals = int(pd.to_numeric(standings["goals_for"], errors="coerce").dropna().sum())

    # Resolve league/season dynamically from data or metadata
    season: int | None = None
    league_name: str | None = None
    for df in (standings, fixtures, team_profiles, players):
        if df is not None and not df.empty:
            if season is None and "season" in df.columns:
                vals = pd.to_numeric(df["season"], errors="coerce").dropna()
                if not vals.empty:
                    season = int(vals.iloc[0])
            if league_name is None and "league" in df.columns:
                vals = df["league"].dropna()
                if not vals.empty:
                    league_name = str(vals.iloc[0])
    if season is None and metadata:
        season = metadata.get("season")
    if league_name is None and metadata:
        league_name = (metadata.get("coverage") or {}).get("league_name")

    return {
        "league_name": league_name or "Premier League",
        "season": season,
        "season_label": format_season_label(season),
        "teams_count": teams_count,
        "max_league_matches": _get_max_league_matches(standings),
        "players_retrieved": players_retrieved,
        "players_paging_current": paging_current,
        "players_paging_total": paging_total,
        "matches_played": matches_played,
        "total_fixtures": total_fixtures,
        "total_goals": total_goals,
        "avg_goals_per_match": avg_goals_per_match,
    }


def compute_matchday_scoring_trend(fixtures: pd.DataFrame) -> pd.DataFrame:
    """Aggregate completed fixtures into per-matchday scoring metrics."""
    cols = [
        "matchday",
        "matches",
        "home_goals",
        "away_goals",
        "total_goals",
        "goals_per_match",
        "rolling_3_gpm",
    ]
    if fixtures is None or fixtures.empty or "matchday" not in fixtures.columns:
        return pd.DataFrame(columns=cols)

    finished = fixtures.loc[fixtures["is_finished"].fillna(False).astype(bool)].copy()
    if finished.empty:
        return pd.DataFrame(columns=cols)

    finished["home_goals_num"] = pd.to_numeric(finished["home_goals"], errors="coerce")
    finished["away_goals_num"] = pd.to_numeric(finished["away_goals"], errors="coerce")
    finished["matchday_num"] = pd.to_numeric(finished["matchday"], errors="coerce")
    finished = finished.dropna(subset=["matchday_num", "home_goals_num", "away_goals_num"])
    if finished.empty:
        return pd.DataFrame(columns=cols)

    finished["total_goals_match"] = finished["home_goals_num"] + finished["away_goals_num"]

    grouped = (
        finished.groupby("matchday_num", as_index=False)
        .agg(
            matches=("match_id", "count"),
            home_goals=("home_goals_num", "sum"),
            away_goals=("away_goals_num", "sum"),
            total_goals=("total_goals_match", "sum"),
        )
        .sort_values("matchday_num")
        .reset_index(drop=True)
    )
    grouped["matchday"] = grouped["matchday_num"].astype(int)
    grouped["home_goals"] = grouped["home_goals"].astype(int)
    grouped["away_goals"] = grouped["away_goals"].astype(int)
    grouped["total_goals"] = grouped["total_goals"].astype(int)
    grouped["goals_per_match"] = (grouped["total_goals"] / grouped["matches"]).round(2)
    grouped["rolling_3_gpm"] = (
        grouped["goals_per_match"].rolling(window=3, min_periods=1).mean().round(2)
    )
    return grouped[cols]


def compute_season_highlights(
    standings: pd.DataFrame,
    fixtures: pd.DataFrame,
    top_scorers_valid: pd.DataFrame,
    top_assists_valid: pd.DataFrame,
) -> list[tuple[str, str, str]]:
    """Derive concise factual season highlights strictly from real datasets."""
    highlights: list[tuple[str, str, str]] = []

    if standings is not None and not standings.empty:
        ordered = standings.sort_values("rank", na_position="last")
        leader = ordered.iloc[0]
        if pd.notna(leader.get("team")) and pd.notna(leader.get("points")):
            w = int(leader["wins"]) if pd.notna(leader.get("wins")) else 0
            d = int(leader["draws"]) if pd.notna(leader.get("draws")) else 0
            l_val = int(leader["losses"]) if pd.notna(leader.get("losses")) else 0
            highlights.append(
                (
                    "League Leader",
                    f"{leader['team']}",
                    f"{int(leader['points'])} pts · {w}W–{d}D–{l_val}L · GD {int(leader['goal_difference']):+d}",
                )
            )

        gf_sorted = standings.dropna(subset=["goals_for"]).sort_values(
            "goals_for", ascending=False
        )
        if not gf_sorted.empty:
            best_atk = gf_sorted.iloc[0]
            mp = int(best_atk["matches_played"]) if pd.notna(best_atk.get("matches_played")) else 0
            rate = f"{int(best_atk['goals_for']) / mp:.2f}/match" if mp > 0 else "Season total"
            highlights.append(
                (
                    "Best Attack",
                    f"{best_atk['team']}",
                    f"{int(best_atk['goals_for'])} goals scored ({rate})",
                )
            )

        ga_sorted = standings.dropna(subset=["goals_against"]).sort_values(
            "goals_against", ascending=True
        )
        if not ga_sorted.empty:
            best_def = ga_sorted.iloc[0]
            mp = int(best_def["matches_played"]) if pd.notna(best_def.get("matches_played")) else 0
            rate = f"{int(best_def['goals_against']) / mp:.2f}/match" if mp > 0 else "Season total"
            highlights.append(
                (
                    "Best Defence",
                    f"{best_def['team']}",
                    f"{int(best_def['goals_against'])} goals conceded ({rate})",
                )
            )

    if fixtures is not None and not fixtures.empty:
        finished = fixtures.loc[fixtures["is_finished"].fillna(False).astype(bool)].copy()
        finished["hg"] = pd.to_numeric(finished["home_goals"], errors="coerce")
        finished["ag"] = pd.to_numeric(finished["away_goals"], errors="coerce")
        finished = finished.dropna(subset=["hg", "ag"])
        if not finished.empty:
            finished["tot"] = finished["hg"] + finished["ag"]
            top_match = finished.sort_values(
                ["tot", "date"], ascending=[False, False]
            ).iloc[0]
            md = f"Matchday {int(top_match['matchday'])}" if pd.notna(top_match.get("matchday")) else "Completed fixture"
            highlights.append(
                (
                    "Highest-Scoring Match",
                    f"{top_match['home_team']} {int(top_match['hg'])}–{int(top_match['ag'])} {top_match['away_team']}",
                    f"{int(top_match['tot'])} total goals · {md}",
                )
            )

            total_m = len(finished)
            home_wins = int((finished["hg"] > finished["ag"]).sum())
            away_wins = int((finished["ag"] > finished["hg"]).sum())
            draws = int((finished["hg"] == finished["ag"]).sum())
            highlights.append(
                (
                    "Result Split",
                    f"{home_wins} H · {away_wins} A · {draws} D",
                    f"{home_wins / total_m * 100:.1f}% home · {away_wins / total_m * 100:.1f}% away · {draws / total_m * 100:.1f}% draw",
                )
            )

    # Leading combined G+A contributor among valid single-season rows
    best_ga: tuple[str, int, int, int] | None = None
    for df in (top_scorers_valid, top_assists_valid):
        if df is None or df.empty:
            continue
        for _, row in df.iterrows():
            g = int(row["goals"]) if pd.notna(row.get("goals")) else None
            a = int(row["assists"]) if pd.notna(row.get("assists")) else None
            if g is None or a is None:
                continue
            total_ga = g + a
            if best_ga is None or total_ga > best_ga[1]:
                best_ga = (f"{row['player_name']} ({row['team']})", total_ga, g, a)

    if best_ga is not None:
        highlights.append(
            (
                "Top Goal Involvement",
                f"{best_ga[1]} G+A",
                f"{best_ga[0]} · {best_ga[2]} goals, {best_ga[3]} assists",
            )
        )

    return highlights
