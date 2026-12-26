"""Reusable Pandas/NumPy calculations for Match Analysis.

Built strictly on verified local snapshot DataFrames (``fixtures`` and
``standings``). Reuses ``compute_matchday_scoring_trend`` and
``build_enriched_standings`` so core logic is never duplicated.
"""

from __future__ import annotations

from datetime import date
from typing import Any

import numpy as np
import pandas as pd

from data_processing.analytics import compute_matchday_scoring_trend, format_season_label
from data_processing.league_analytics import build_enriched_standings


def enrich_matches(fixtures: pd.DataFrame) -> pd.DataFrame:
    """Return completed matches enriched with goal splits, labels, and result tags."""
    if fixtures is None or fixtures.empty:
        return pd.DataFrame()

    df = fixtures.loc[fixtures["is_finished"].fillna(False).astype(bool)].copy()
    df["home_goals"] = pd.to_numeric(df["home_goals"], errors="coerce")
    df["away_goals"] = pd.to_numeric(df["away_goals"], errors="coerce")
    df = df.dropna(subset=["home_goals", "away_goals"])
    if df.empty:
        return pd.DataFrame()

    df["home_goals"] = df["home_goals"].astype(int)
    df["away_goals"] = df["away_goals"].astype(int)
    df["total_goals"] = (df["home_goals"] + df["away_goals"]).astype(int)
    df["goal_margin"] = (df["home_goals"] - df["away_goals"]).abs().astype(int)

    df["halftime_home"] = pd.to_numeric(df.get("halftime_home"), errors="coerce").astype("Int64")
    df["halftime_away"] = pd.to_numeric(df.get("halftime_away"), errors="coerce").astype("Int64")

    # Compute 2nd-half goals only when valid halftime & fulltime scores exist
    valid_h_ht = df["halftime_home"].notna()
    valid_a_ht = df["halftime_away"].notna()
    df["second_half_home"] = pd.Series(pd.NA, index=df.index, dtype="Int64")
    df["second_half_away"] = pd.Series(pd.NA, index=df.index, dtype="Int64")
    df.loc[valid_h_ht, "second_half_home"] = (
        df.loc[valid_h_ht, "home_goals"] - df.loc[valid_h_ht, "halftime_home"].astype(int)
    ).astype("Int64")
    df.loc[valid_a_ht, "second_half_away"] = (
        df.loc[valid_a_ht, "away_goals"] - df.loc[valid_a_ht, "halftime_away"].astype(int)
    ).astype("Int64")

    df["result_code"] = np.where(
        df["home_goals"] > df["away_goals"],
        "H",
        np.where(df["away_goals"] > df["home_goals"], "A", "D"),
    )
    df["result_label"] = np.where(
        df["result_code"] == "H",
        "Home Win",
        np.where(df["result_code"] == "A", "Away Win", "Draw"),
    )

    dt_series = pd.to_datetime(df["date"], errors="coerce", utc=True)
    df["date"] = dt_series
    df["date_only"] = dt_series.dt.date
    df["date_label"] = dt_series.dt.strftime("%Y-%m-%d").fillna("—")
    df["matchday"] = pd.to_numeric(df["matchday"], errors="coerce").astype("Int64")

    labels: list[str] = []
    for _, r in df.iterrows():
        md_txt = f"MD {int(r['matchday'])}" if pd.notna(r["matchday"]) else "Match"
        labels.append(
            f"{md_txt} · {r['home_team']} {r['home_goals']}–{r['away_goals']} "
            f"{r['away_team']} ({r['date_label']})"
        )
    df["display_label"] = labels

    return df.sort_values(["date", "match_id"], ascending=[False, False], na_position="last").reset_index(drop=True)


def filter_matches(
    matches_df: pd.DataFrame,
    club: str = "All Clubs",
    matchday: str = "All Matchdays",
    result_label: str = "All Results",
    date_start: date | None = None,
    date_end: date | None = None,
    search_query: str = "",
) -> pd.DataFrame:
    """Apply club, matchday, result, date range, and team-search filters cleanly."""
    if matches_df is None or matches_df.empty:
        return pd.DataFrame()

    out = matches_df.copy()
    if club and club != "All Clubs":
        out = out[(out["home_team"] == club) | (out["away_team"] == club)]

    if matchday and matchday != "All Matchdays":
        try:
            md_int = int(matchday)
            out = out[out["matchday"] == md_int]
        except ValueError:
            pass

    if result_label and result_label != "All Results":
        out = out[out["result_label"] == result_label]

    if date_start is not None:
        out = out[out["date_only"].notna() & (out["date_only"] >= date_start)]
    if date_end is not None:
        out = out[out["date_only"].notna() & (out["date_only"] <= date_end)]

    query = search_query.strip().lower()
    if query:
        home_hit = out["home_team"].astype(str).str.lower().str.contains(query, na=False)
        away_hit = out["away_team"].astype(str).str.lower().str.contains(query, na=False)
        out = out[home_hit | away_hit]

    return out.reset_index(drop=True)


def get_match_details(
    matches_df: pd.DataFrame,
    standings: pd.DataFrame,
    match_id: int,
) -> dict[str, Any]:
    """Return full detail record and venue-specific season context for one match."""
    if matches_df is None or matches_df.empty:
        return {}

    hit = matches_df.loc[matches_df["match_id"] == match_id]
    if hit.empty:
        return {}
    row = hit.iloc[0].to_dict()

    enriched_st = build_enriched_standings(standings)

    def _club_ctx(team_name: str, is_home: bool) -> dict[str, Any]:
        if enriched_st.empty:
            return {}
        m = enriched_st.loc[enriched_st["team"] == team_name]
        if m.empty:
            return {}
        s = m.iloc[0]
        vp = int(s["home_played"] if is_home else s["away_played"])
        vgf = int(s["home_goals_for"] if is_home else s["away_goals_for"])
        vga = int(s["home_goals_against"] if is_home else s["away_goals_against"])
        vw = int(s["home_wins"] if is_home else s["away_wins"])
        vd = int(s["home_draws"] if is_home else s["away_draws"])
        vl = int(s["home_losses"] if is_home else s["away_losses"])
        vpts = int(s["home_points"] if is_home else s["away_points"])
        return {
            "team": team_name,
            "team_id": int(s["team_id"]) if pd.notna(s.get("team_id")) else None,
            "rank": int(s["rank"]) if pd.notna(s.get("rank")) else None,
            "points": int(s["points"]) if pd.notna(s.get("points")) else None,
            "venue_played": vp,
            "venue_record": f"{vw}W–{vd}D–{vl}L",
            "venue_pts": vpts,
            "venue_avg_gf": round(vgf / vp, 2) if vp > 0 else None,
            "venue_avg_ga": round(vga / vp, 2) if vp > 0 else None,
        }

    return {
        "match": row,
        "home_ctx": _club_ctx(str(row["home_team"]), is_home=True),
        "away_ctx": _club_ctx(str(row["away_team"]), is_home=False),
    }


def get_highest_scoring_matches(matches_df: pd.DataFrame, limit: int = 10) -> pd.DataFrame:
    """Return top-N highest-scoring completed fixtures."""
    if matches_df is None or matches_df.empty:
        return pd.DataFrame()
    return (
        matches_df.sort_values(
            ["total_goals", "goal_margin", "date"],
            ascending=[False, False, False],
            na_position="last",
        )
        .head(limit)
        .reset_index(drop=True)
    )


def compute_result_outcome_counts(matches_df: pd.DataFrame) -> dict[str, Any]:
    """Count Home Wins, Away Wins, and Draws across a completed match DataFrame."""
    if matches_df is None or matches_df.empty:
        return {
            "total": 0,
            "home_wins": 0,
            "away_wins": 0,
            "draws": 0,
            "home_pct": 0.0,
            "away_pct": 0.0,
            "draw_pct": 0.0,
        }
    total = int(len(matches_df))
    hw = int((matches_df["result_code"] == "H").sum())
    aw = int((matches_df["result_code"] == "A").sum())
    dr = int((matches_df["result_code"] == "D").sum())
    return {
        "total": total,
        "home_wins": hw,
        "away_wins": aw,
        "draws": dr,
        "home_pct": round(hw / total * 100, 1),
        "away_pct": round(aw / total * 100, 1),
        "draw_pct": round(dr / total * 100, 1),
    }


def compute_goals_distribution(matches_df: pd.DataFrame) -> pd.DataFrame:
    """Return match frequency grouped by total goals in each match."""
    if matches_df is None or matches_df.empty:
        return pd.DataFrame(columns=["total_goals", "matches"])
    counts = matches_df["total_goals"].value_counts().sort_index()
    return pd.DataFrame({"total_goals": counts.index.astype(int), "matches": counts.values.astype(int)})


def compute_halves_summary(matches_df: pd.DataFrame) -> dict[str, int | None]:
    """Return league-wide 1st-half vs. 2nd-half goal totals from valid records."""
    if matches_df is None or matches_df.empty:
        return {"first_half": None, "second_half": None, "total": None}
    valid = matches_df.dropna(subset=["halftime_home", "halftime_away", "second_half_home", "second_half_away"])
    if valid.empty:
        return {"first_half": None, "second_half": None, "total": None}
    fh = int((valid["halftime_home"].astype(int) + valid["halftime_away"].astype(int)).sum())
    sh = int((valid["second_half_home"].astype(int) + valid["second_half_away"].astype(int)).sum())
    return {"first_half": fh, "second_half": sh, "total": fh + sh}


def get_match_analysis_meta(matches_df: pd.DataFrame) -> dict[str, Any]:
    """Extract league name, season label, and matchday/date bounds."""
    if matches_df is None or matches_df.empty:
        return {"league_name": "Premier League", "season_label": "—", "avg_gpm": None}
    season_vals = pd.to_numeric(matches_df.get("season"), errors="coerce").dropna()
    season_int = int(season_vals.iloc[0]) if not season_vals.empty else None
    league_vals = matches_df["league"].dropna() if "league" in matches_df.columns else pd.Series(dtype=str)
    league_name = str(league_vals.iloc[0]) if not league_vals.empty else "Premier League"
    avg_gpm = round(float(matches_df["total_goals"].mean()), 2)
    return {
        "league_name": league_name,
        "season_label": format_season_label(season_int),
        "avg_gpm": avg_gpm,
        "matchday_trend": compute_matchday_scoring_trend(matches_df),
    }
