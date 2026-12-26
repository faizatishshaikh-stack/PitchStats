"""Reusable league-wide Pandas/NumPy analytical calculations.

Built strictly on verified local snapshot DataFrames (``standings`` and
``fixtures``). Reuses ``compute_season_kpis`` and ``compute_matchday_scoring_trend``
from ``data_processing.analytics`` to avoid duplicating core logic.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from data_processing.analytics import (
    compute_matchday_scoring_trend,
    compute_season_kpis,
)


def build_enriched_standings(standings: pd.DataFrame) -> pd.DataFrame:
    """Return standings enriched with per-match rates, home/away points, and tier labels."""
    if standings is None or standings.empty:
        return pd.DataFrame()

    df = standings.copy()
    mp = pd.to_numeric(df["matches_played"], errors="coerce")
    gf = pd.to_numeric(df["goals_for"], errors="coerce")
    ga = pd.to_numeric(df["goals_against"], errors="coerce")
    gd = pd.to_numeric(df["goal_difference"], errors="coerce")
    ranks = pd.to_numeric(df["rank"], errors="coerce")

    valid_mp = mp.notna() & (mp > 0)
    df["gf_per_match"] = np.where(valid_mp, (gf / mp).round(2), np.nan)
    df["ga_per_match"] = np.where(valid_mp, (ga / mp).round(2), np.nan)
    df["gd_per_match"] = np.where(valid_mp, (gd / mp).round(2), np.nan)
    df["total_match_events"] = (gf + ga).astype("Int64")

    hw = pd.to_numeric(df["home_wins"], errors="coerce")
    hd = pd.to_numeric(df["home_draws"], errors="coerce")
    hp = pd.to_numeric(df["home_played"], errors="coerce")
    hgf = pd.to_numeric(df["home_goals_for"], errors="coerce")
    hga = pd.to_numeric(df["home_goals_against"], errors="coerce")

    aw = pd.to_numeric(df["away_wins"], errors="coerce")
    ad = pd.to_numeric(df["away_draws"], errors="coerce")
    ap = pd.to_numeric(df["away_played"], errors="coerce")
    agf = pd.to_numeric(df["away_goals_for"], errors="coerce")
    aga = pd.to_numeric(df["away_goals_against"], errors="coerce")

    df["home_points"] = (hw * 3 + hd).astype("Int64")
    df["away_points"] = (aw * 3 + ad).astype("Int64")
    df["home_minus_away_pts"] = (df["home_points"] - df["away_points"]).astype("Int64")
    df["home_gd"] = (hgf - hga).astype("Int64")
    df["away_gd"] = (agf - aga).astype("Int64")
    df["home_ppm"] = np.where(hp.notna() & (hp > 0), (df["home_points"].astype(float) / hp).round(2), np.nan)
    df["away_ppm"] = np.where(ap.notna() & (ap > 0), (df["away_points"].astype(float) / ap).round(2), np.nan)

    # Derive league tier cleanly from description / rank
    desc = df["description"].astype("string").fillna("")
    tiers: list[str] = []
    for r, d in zip(ranks, desc):
        if pd.notna(r) and int(r) <= 4:
            tiers.append("Top 4")
        elif "relegation" in str(d).lower() or (pd.notna(r) and int(r) >= 18):
            tiers.append("Relegation")
        else:
            tiers.append("Mid-Table")
    df["tier"] = tiers

    return df.sort_values("rank", na_position="last").reset_index(drop=True)


def _expand_team_matches(fixtures: pd.DataFrame) -> pd.DataFrame:
    """Convert completed fixtures into one row per team per match."""
    cols = ["team_id", "team", "date", "matchday", "gf", "ga", "pts", "result", "is_home"]
    if fixtures is None or fixtures.empty:
        return pd.DataFrame(columns=cols)

    fin = fixtures.loc[fixtures["is_finished"].fillna(False).astype(bool)].copy()
    fin["hg"] = pd.to_numeric(fin["home_goals"], errors="coerce")
    fin["ag"] = pd.to_numeric(fin["away_goals"], errors="coerce")
    fin = fin.dropna(subset=["hg", "ag"])
    if fin.empty:
        return pd.DataFrame(columns=cols)

    home = pd.DataFrame(
        {
            "team_id": fin["home_team_id"],
            "team": fin["home_team"],
            "date": fin["date"],
            "matchday": pd.to_numeric(fin["matchday"], errors="coerce"),
            "gf": fin["hg"].astype(int),
            "ga": fin["ag"].astype(int),
            "is_home": True,
        }
    )
    away = pd.DataFrame(
        {
            "team_id": fin["away_team_id"],
            "team": fin["away_team"],
            "date": fin["date"],
            "matchday": pd.to_numeric(fin["matchday"], errors="coerce"),
            "gf": fin["ag"].astype(int),
            "ga": fin["hg"].astype(int),
            "is_home": False,
        }
    )
    both = pd.concat([home, away], ignore_index=True)
    both["pts"] = np.where(both["gf"] > both["ga"], 3, np.where(both["gf"] == both["ga"], 1, 0))
    both["result"] = np.where(both["gf"] > both["ga"], "W", np.where(both["gf"] == both["ga"], "D", "L"))
    return both.sort_values(["team", "date", "matchday"], na_position="last").reset_index(drop=True)


def _longest_streak(results: list[str], target_set: set[str]) -> int:
    best = 0
    current = 0
    for r in results:
        if r in target_set:
            current += 1
            if current > best:
                best = current
        else:
            current = 0
    return best


def compute_form_and_consistency(
    fixtures: pd.DataFrame,
    standings: pd.DataFrame,
) -> pd.DataFrame:
    """Compute recent form, first/second-half splits, and consistency metrics per club."""
    team_logs = _expand_team_matches(fixtures)
    if team_logs.empty:
        return pd.DataFrame()

    rank_map: dict[str, int] = {}
    if standings is not None and not standings.empty:
        for _, row in standings.iterrows():
            if pd.notna(row.get("team")) and pd.notna(row.get("rank")):
                rank_map[str(row["team"])] = int(row["rank"])

    rows: list[dict[str, Any]] = []
    for team_name, grp in team_logs.groupby("team", sort=False):
        grp = grp.sort_values(["date", "matchday"], na_position="last")
        results = grp["result"].tolist()
        pts_arr = grp["pts"].to_numpy(dtype=float)
        tid = int(grp["team_id"].dropna().iloc[0]) if grp["team_id"].notna().any() else None

        last5 = grp.tail(5)
        last10 = grp.tail(10)

        # First-half (MD 1–19) vs Second-half (MD 20–38) based on matchday midpoint
        max_md = grp["matchday"].max()
        split_md = int(max_md // 2) if pd.notna(max_md) and max_md >= 2 else 19
        h1 = grp.loc[grp["matchday"].notna() & (grp["matchday"] <= split_md)]
        h2 = grp.loc[grp["matchday"].notna() & (grp["matchday"] > split_md)]

        h1_pts = int(h1["pts"].sum()) if not h1.empty else None
        h2_pts = int(h2["pts"].sum()) if not h2.empty else None
        pts_swing = (h2_pts - h1_pts) if (h1_pts is not None and h2_pts is not None) else None

        total_m = len(grp)
        rows.append(
            {
                "rank": rank_map.get(str(team_name)),
                "team_id": tid,
                "team": str(team_name),
                "matches_logged": total_m,
                "recent_5_form": "".join(last5["result"].tolist()),
                "last_5_pts": int(last5["pts"].sum()),
                "last_10_pts": int(last10["pts"].sum()),
                "first_half_pts": h1_pts,
                "second_half_pts": h2_pts,
                "pts_swing": pts_swing,
                "unbeaten_max": _longest_streak(results, {"W", "D"}),
                "win_streak_max": _longest_streak(results, {"W"}),
                "unbeaten_pct": round((sum(1 for r in results if r in ("W", "D")) / total_m) * 100, 1),
                "points_std": round(float(np.std(pts_arr)), 2),
                "clean_sheets": int((grp["ga"] == 0).sum()),
            }
        )

    return pd.DataFrame(rows).sort_values("rank", na_position="last").reset_index(drop=True)


def compute_league_summary_stats(
    standings: pd.DataFrame,
    team_profiles: pd.DataFrame,
    players: pd.DataFrame,
    fixtures: pd.DataFrame,
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build consolidated league-level stats reusing ``compute_season_kpis``."""
    base = compute_season_kpis(
        standings=standings,
        team_profiles=team_profiles,
        players=players,
        fixtures=fixtures,
        metadata=metadata,
    )
    enriched = build_enriched_standings(standings)

    home_wins = away_wins = draws = 0
    home_goals = away_goals = 0
    home_win_pct = away_win_pct = draw_pct = 0.0
    goals_dist = pd.DataFrame(columns=["total_goals", "matches"])

    if fixtures is not None and not fixtures.empty:
        fin = fixtures.loc[fixtures["is_finished"].fillna(False).astype(bool)].copy()
        fin["hg"] = pd.to_numeric(fin["home_goals"], errors="coerce")
        fin["ag"] = pd.to_numeric(fin["away_goals"], errors="coerce")
        fin = fin.dropna(subset=["hg", "ag"])
        if not fin.empty:
            total_m = len(fin)
            home_wins = int((fin["hg"] > fin["ag"]).sum())
            away_wins = int((fin["ag"] > fin["hg"]).sum())
            draws = int((fin["hg"] == fin["ag"]).sum())
            home_goals = int(fin["hg"].sum())
            away_goals = int(fin["ag"].sum())
            home_win_pct = round(home_wins / total_m * 100, 1)
            away_win_pct = round(away_wins / total_m * 100, 1)
            draw_pct = round(draws / total_m * 100, 1)

            tot = (fin["hg"] + fin["ag"]).astype(int)
            counts = tot.value_counts().sort_index()
            goals_dist = pd.DataFrame(
                {"total_goals": counts.index.astype(int), "matches": counts.values.astype(int)}
            )

    highest_scorer_team = None
    lowest_conceded_team = None
    if not enriched.empty:
        gf_top = enriched.dropna(subset=["goals_for"]).sort_values("goals_for", ascending=False).iloc[0]
        ga_top = enriched.dropna(subset=["goals_against"]).sort_values("goals_against", ascending=True).iloc[0]
        highest_scorer_team = (str(gf_top["team"]), int(gf_top["goals_for"]), float(gf_top["gf_per_match"]))
        lowest_conceded_team = (str(ga_top["team"]), int(ga_top["goals_against"]), float(ga_top["ga_per_match"]))

    base.update(
        {
            "home_wins": home_wins,
            "away_wins": away_wins,
            "draws": draws,
            "home_win_pct": home_win_pct,
            "away_win_pct": away_win_pct,
            "draw_pct": draw_pct,
            "home_goals": home_goals,
            "away_goals": away_goals,
            "highest_scorer_team": highest_scorer_team,
            "lowest_conceded_team": lowest_conceded_team,
            "goals_distribution": goals_dist,
            "matchday_trend": compute_matchday_scoring_trend(fixtures),
        }
    )
    return base


def compute_league_findings(
    enriched_standings: pd.DataFrame,
    consistency_df: pd.DataFrame,
) -> list[dict[str, Any]]:
    """Derive strictly data-backed analytical findings from real club records."""
    findings: list[dict[str, Any]] = []
    if enriched_standings is None or enriched_standings.empty:
        return findings

    df = enriched_standings.copy()
    avg_gf = float(df["goals_for"].mean())
    avg_ga = float(df["goals_against"].mean())

    # 1. Strong attack but leaky defence (above average GF AND above average GA)
    high_event = df[(df["goals_for"] > avg_gf) & (df["goals_against"] > avg_ga)].copy()
    if not high_event.empty:
        high_event = high_event.sort_values("total_match_events", ascending=False)
        top = high_event.iloc[0]
        names = ", ".join(high_event["team"].astype(str).tolist())
        findings.append(
            {
                "category": "Attack vs. Defence Imbalance",
                "headline": f"{top['team']} led high-event clubs",
                "detail": (
                    f"{top['team']} scored {int(top['goals_for'])} (avg {avg_gf:.1f}) while conceding "
                    f"{int(top['goals_against'])} (avg {avg_ga:.1f}). Clubs above league average in both "
                    f"goals scored and conceded: {names}."
                ),
                "team_ids": [int(top["team_id"])] if pd.notna(top.get("team_id")) else [],
            }
        )

    # 2. Strongest home advantage & any road warriors (away > home)
    ha = df.dropna(subset=["home_minus_away_pts"]).sort_values(
        "home_minus_away_pts", ascending=False
    )
    if not ha.empty:
        strongest_home = ha.iloc[0]
        away_better = ha[ha["home_minus_away_pts"] < 0]
        away_note = (
            f" Only {', '.join(away_better['team'].astype(str).tolist())} earned more points away than at home."
            if not away_better.empty
            else " Every club earned at least as many points at home as away."
        )
        findings.append(
            {
                "category": "Home Advantage Gap",
                "headline": f"{strongest_home['team']}: {int(strongest_home['home_minus_away_pts']):+d} pts at home",
                "detail": (
                    f"Earned {int(strongest_home['home_points'])} points at home vs "
                    f"{int(strongest_home['away_points'])} away.{away_note}"
                ),
                "team_ids": [int(strongest_home["team_id"])] if pd.notna(strongest_home.get("team_id")) else [],
            }
        )

    # 3. Identical points separated by goal difference
    tie_groups = []
    for pts_val, grp in df.groupby("points"):
        if len(grp) >= 2:
            gd_span = int(grp["goal_difference"].max() - grp["goal_difference"].min())
            tie_groups.append((gd_span, int(pts_val), grp.sort_values("goal_difference", ascending=False)))
    if tie_groups:
        tie_groups.sort(key=lambda item: item[0], reverse=True)
        span, pts_val, grp = tie_groups[0]
        best = grp.iloc[0]
        worst = grp.iloc[-1]
        findings.append(
            {
                "category": "Points Tie & Goal Difference",
                "headline": f"{len(grp)} clubs tied on {pts_val} pts ({span}-goal GD gap)",
                "detail": (
                    f"{best['team']} ({int(best['goal_difference']):+d} GD) finished ahead of "
                    f"{worst['team']} ({int(worst['goal_difference']):+d} GD) despite identical points."
                ),
                "team_ids": [
                    int(tid) for tid in (best.get("team_id"), worst.get("team_id")) if pd.notna(tid)
                ],
            }
        )

    # 4. Top vs Bottom gap
    ordered = df.sort_values("rank", na_position="last")
    if len(ordered) >= 2:
        top_club = ordered.iloc[0]
        bot_club = ordered.iloc[-1]
        pts_gap = int(top_club["points"] - bot_club["points"])
        gd_gap = int(top_club["goal_difference"] - bot_club["goal_difference"])
        findings.append(
            {
                "category": "League Separation",
                "headline": f"{pts_gap}-point gap between 1st and {len(ordered)}th",
                "detail": (
                    f"{top_club['team']} ({int(top_club['points'])} pts, {int(top_club['goal_difference']):+d} GD) "
                    f"outscored {bot_club['team']} ({int(bot_club['points'])} pts, {int(bot_club['goal_difference']):+d} GD) "
                    f"by {int(top_club['goals_for'] - bot_club['goals_for'])} goals ({gd_gap} goal-difference swing)."
                ),
                "team_ids": [
                    int(tid) for tid in (top_club.get("team_id"), bot_club.get("team_id")) if pd.notna(tid)
                ],
            }
        )

    # 5. Consistency & biggest second-half swing
    if consistency_df is not None and not consistency_df.empty:
        swing_df = consistency_df.dropna(subset=["pts_swing"]).sort_values(
            "pts_swing", ascending=False
        )
        if not swing_df.empty:
            riser = swing_df.iloc[0]
            faller = swing_df.iloc[-1]
            findings.append(
                {
                    "category": "Season Trajectory Swing",
                    "headline": f"{riser['team']} improved most ({int(riser['pts_swing']):+d} pts)",
                    "detail": (
                        f"Moved from {int(riser['first_half_pts'])} pts (MD 1–19) to "
                        f"{int(riser['second_half_pts'])} pts (MD 20–38). Steepest drop: "
                        f"{faller['team']} ({int(faller['first_half_pts'])} → {int(faller['second_half_pts'])}, "
                        f"{int(faller['pts_swing']):+d} pts)."
                    ),
                    "team_ids": [
                        int(tid) for tid in (riser.get("team_id"), faller.get("team_id")) if pd.notna(tid)
                    ],
                }
            )

        unbeaten_top = consistency_df.sort_values(
            ["unbeaten_max", "unbeaten_pct"], ascending=[False, False]
        ).iloc[0]
        findings.append(
            {
                "category": "Longest Unbeaten Run",
                "headline": f"{unbeaten_top['team']}: {int(unbeaten_top['unbeaten_max'])} matches unbeaten",
                "detail": (
                    f"Avoided defeat in {unbeaten_top['unbeaten_pct']:.1f}% of league matches "
                    f"with {int(unbeaten_top['clean_sheets'])} clean sheets across {int(unbeaten_top['matches_logged'])} fixtures."
                ),
                "team_ids": [int(unbeaten_top["team_id"])] if pd.notna(unbeaten_top.get("team_id")) else [],
            }
        )

    return findings
