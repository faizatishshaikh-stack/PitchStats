"""Reusable club-level Pandas/NumPy calculations for Team Analytics.

Reuses ``build_enriched_standings`` and ``_expand_team_matches`` from
``data_processing.league_analytics`` so core standings and fixture rules live
in one place. No live API calls and no fabricated metrics.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from data_processing.analytics import format_season_label
from data_processing.league_analytics import (
    _expand_team_matches,
    _longest_streak,
    build_enriched_standings,
)


def get_ordered_team_options(standings: pd.DataFrame) -> list[tuple[int, str]]:
    """Return ``[(rank, team_name), ...]`` ordered by league table position."""
    if standings is None or standings.empty:
        return []
    df = standings.dropna(subset=["team"]).sort_values("rank", na_position="last")
    return [
        (int(r["rank"]) if pd.notna(r.get("rank")) else idx, str(r["team"]))
        for idx, (_, r) in enumerate(df.iterrows(), start=1)
    ]


def get_team_match_history(fixtures: pd.DataFrame, team_name: str) -> pd.DataFrame:
    """Return chronological completed match log for one club."""
    cols = [
        "match_num",
        "match_id",
        "date",
        "date_label",
        "matchday",
        "venue",
        "opponent_id",
        "opponent",
        "goals_for",
        "goals_against",
        "goal_diff",
        "score_label",
        "result",
        "points",
        "cumulative_points",
        "cumulative_gf",
        "cumulative_ga",
        "stadium",
    ]
    if fixtures is None or fixtures.empty:
        return pd.DataFrame(columns=cols)

    fin = fixtures.loc[fixtures["is_finished"].fillna(False).astype(bool)].copy()
    mask = (fin["home_team"] == team_name) | (fin["away_team"] == team_name)
    club_fx = fin.loc[mask].copy()
    if club_fx.empty:
        return pd.DataFrame(columns=cols)

    club_fx["hg"] = pd.to_numeric(club_fx["home_goals"], errors="coerce")
    club_fx["ag"] = pd.to_numeric(club_fx["away_goals"], errors="coerce")
    club_fx = club_fx.dropna(subset=["hg", "ag"]).sort_values(
        ["date", "matchday", "match_id"], na_position="last"
    )
    if club_fx.empty:
        return pd.DataFrame(columns=cols)

    rows: list[dict[str, Any]] = []
    for match_num, (_, r) in enumerate(club_fx.iterrows(), start=1):
        is_home = str(r["home_team"]) == team_name
        gf = int(r["hg"]) if is_home else int(r["ag"])
        ga = int(r["ag"]) if is_home else int(r["hg"])
        opponent = str(r["away_team"]) if is_home else str(r["home_team"])
        opp_raw_id = r.get("away_team_id") if is_home else r.get("home_team_id")
        opp_id = int(opp_raw_id) if pd.notna(opp_raw_id) else None

        if gf > ga:
            res, pts = "W", 3
        elif gf == ga:
            res, pts = "D", 1
        else:
            res, pts = "L", 0

        dt = r.get("date")
        date_label = dt.strftime("%Y-%m-%d") if pd.notna(dt) and hasattr(dt, "strftime") else "—"
        md = int(r["matchday"]) if pd.notna(r.get("matchday")) else None

        rows.append(
            {
                "match_num": match_num,
                "match_id": int(r["match_id"]) if pd.notna(r.get("match_id")) else None,
                "date": dt,
                "date_label": date_label,
                "matchday": md,
                "venue": "Home" if is_home else "Away",
                "opponent_id": opp_id,
                "opponent": opponent,
                "goals_for": gf,
                "goals_against": ga,
                "goal_diff": gf - ga,
                "score_label": f"{gf}–{ga}",
                "result": res,
                "points": pts,
                "stadium": str(r["venue"]) if pd.notna(r.get("venue")) else "—",
            }
        )

    out = pd.DataFrame(rows)
    out["cumulative_points"] = out["points"].cumsum().astype(int)
    out["cumulative_gf"] = out["goals_for"].cumsum().astype(int)
    out["cumulative_ga"] = out["goals_against"].cumsum().astype(int)
    return out[cols]


def compute_league_avg_points_curve(fixtures: pd.DataFrame) -> pd.DataFrame:
    """Compute average cumulative points across all clubs by chronological match number."""
    logs = _expand_team_matches(fixtures)
    if logs.empty:
        return pd.DataFrame(columns=["match_num", "avg_cum_points"])

    logs = logs.sort_values(["team", "date", "matchday"], na_position="last").copy()
    logs["match_num"] = logs.groupby("team").cumcount() + 1
    logs["cum_pts"] = logs.groupby("team")["pts"].cumsum()

    avg = (
        logs.groupby("match_num", as_index=False)["cum_pts"]
        .mean()
        .rename(columns={"cum_pts": "avg_cum_points"})
    )
    avg["avg_cum_points"] = avg["avg_cum_points"].round(2)
    return avg


def _format_extreme_match(df: pd.DataFrame, best: bool = True) -> str:
    if df.empty:
        return "—"
    subset = df[df["goal_diff"] > 0] if best else df[df["goal_diff"] < 0]
    if subset.empty:
        return "None"
    sort_cols = ["goal_diff", "goals_for"] if best else ["goal_diff", "goals_against"]
    sort_asc = [False, False] if best else [True, False]
    row = subset.sort_values(sort_cols, ascending=sort_asc).iloc[0]
    venue_short = "H" if row["venue"] == "Home" else "A"
    return f"{row['score_label']} vs {row['opponent']} ({venue_short}, MD {row['matchday']})"


def compute_team_detail(
    standings: pd.DataFrame,
    team_profiles: pd.DataFrame,
    fixtures: pd.DataFrame,
    team_name: str,
) -> dict[str, Any]:
    """Build consolidated analytical dictionary for one selected Premier League club."""
    enriched = build_enriched_standings(standings)
    match_df = enriched.loc[enriched["team"] == team_name]
    if match_df.empty:
        return {}

    st_row = match_df.iloc[0].to_dict()
    team_id = int(st_row["team_id"]) if pd.notna(st_row.get("team_id")) else None

    # Profile metadata from team_profiles.csv
    profile: dict[str, Any] = {
        "team_id": team_id,
        "team": team_name,
        "code": None,
        "country": None,
        "founded": None,
        "venue_name": None,
        "venue_city": None,
        "venue_capacity": None,
        "venue_surface": None,
    }
    if team_profiles is not None and not team_profiles.empty:
        p_match = team_profiles.loc[team_profiles["team"] == team_name]
        if not p_match.empty:
            p_row = p_match.iloc[0]
            for key in profile:
                if key in p_row and pd.notna(p_row[key]):
                    profile[key] = p_row[key]

    # League averages for apples-to-apples benchmarking
    league_avgs = {
        "avg_gf": round(float(enriched["goals_for"].mean()), 2),
        "avg_ga": round(float(enriched["goals_against"].mean()), 2),
        "avg_gf_m": round(float(enriched["gf_per_match"].mean()), 2),
        "avg_ga_m": round(float(enriched["ga_per_match"].mean()), 2),
        "avg_points": round(float(enriched["points"].mean()), 2),
        "avg_win_pct": round(
            float((enriched["wins"] / enriched["matches_played"].replace(0, np.nan)).mean() * 100),
            1,
        ),
    }

    history = get_team_match_history(fixtures, team_name)
    mp = int(st_row["matches_played"]) if pd.notna(st_row.get("matches_played")) else 0
    wins = int(st_row["wins"]) if pd.notna(st_row.get("wins")) else 0
    draws = int(st_row["draws"]) if pd.notna(st_row.get("draws")) else 0
    losses = int(st_row["losses"]) if pd.notna(st_row.get("losses")) else 0

    win_pct = round((wins / mp) * 100, 1) if mp > 0 else None
    draw_pct = round((draws / mp) * 100, 1) if mp > 0 else None
    loss_pct = round((losses / mp) * 100, 1) if mp > 0 else None

    clean_sheets = int((history["goals_against"] == 0).sum()) if not history.empty else None
    failed_to_score = int((history["goals_for"] == 0).sum()) if not history.empty else None
    recent_5_df = history.tail(5) if not history.empty else pd.DataFrame()
    recent_5_form = "".join(recent_5_df["result"].tolist()) if not recent_5_df.empty else str(st_row.get("form") or "")
    recent_5_pts = int(recent_5_df["points"].sum()) if not recent_5_df.empty else None
    unbeaten_max = _longest_streak(history["result"].tolist(), {"W", "D"}) if not history.empty else None
    win_streak_max = _longest_streak(history["result"].tolist(), {"W"}) if not history.empty else None

    # First vs Second half points split
    h1_pts = h2_pts = None
    if not history.empty:
        max_md = history["matchday"].dropna().max()
        split_md = int(max_md // 2) if pd.notna(max_md) and max_md >= 2 else 19
        h1_pts = int(history.loc[history["matchday"].notna() & (history["matchday"] <= split_md), "points"].sum())
        h2_pts = int(history.loc[history["matchday"].notna() & (history["matchday"] > split_md), "points"].sum())

    season_val = int(st_row["season"]) if pd.notna(st_row.get("season")) else None
    league_name = str(st_row["league"]) if pd.notna(st_row.get("league")) else "Premier League"

    return {
        "league_name": league_name,
        "season_label": format_season_label(season_val),
        "profile": profile,
        "standing": st_row,
        "league_avgs": league_avgs,
        "derived": {
            "win_pct": win_pct,
            "draw_pct": draw_pct,
            "loss_pct": loss_pct,
            "clean_sheets": clean_sheets,
            "clean_sheet_pct": round((clean_sheets / mp) * 100, 1) if (clean_sheets is not None and mp > 0) else None,
            "failed_to_score": failed_to_score,
            "recent_5_form": recent_5_form,
            "recent_5_pts": recent_5_pts,
            "unbeaten_max": unbeaten_max,
            "win_streak_max": win_streak_max,
            "first_half_pts": h1_pts,
            "second_half_pts": h2_pts,
            "biggest_win": _format_extreme_match(history, best=True),
            "heaviest_defeat": _format_extreme_match(history, best=False),
        },
        "history": history,
        "league_avg_curve": compute_league_avg_points_curve(fixtures),
    }
