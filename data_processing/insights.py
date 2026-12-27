"""Reusable Pandas/NumPy statistical insights and dynamic finding generators.

Computes genuine correlations, linear trendlines, scoreline frequencies,
half-by-half patterns, and player efficiency outliers strictly from verified
local CSV snapshots. Never fabricates claims or imputes missing values as zero.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from data_processing.analytics import format_season_label
from data_processing.league_analytics import (
    build_enriched_standings,
    compute_form_and_consistency,
)
from data_processing.match_analytics import (
    compute_halves_summary,
    compute_result_outcome_counts,
    enrich_matches,
)
from data_processing.player_comparison import build_comparison_pool

CORRELATION_VARS: dict[str, str] = {
    "points": "Points",
    "goals_for": "Goals For",
    "goals_against": "Goals Against",
    "goal_difference": "Goal Diff",
    "home_points": "Home Pts",
    "away_points": "Away Pts",
    "wins": "Wins",
    "losses": "Losses",
}


def compute_linear_relationship(
    df: pd.DataFrame,
    x_col: str,
    y_col: str,
) -> dict[str, Any]:
    """Compute Pearson ``r``, ``R^2``, and OLS slope/intercept on valid paired rows."""
    if df is None or df.empty or x_col not in df.columns or y_col not in df.columns:
        return {"n": 0, "r": None, "r2": None, "slope": None, "intercept": None}

    x = pd.to_numeric(df[x_col], errors="coerce")
    y = pd.to_numeric(df[y_col], errors="coerce")
    valid = x.notna() & y.notna()
    xv = x[valid].to_numpy(dtype=float)
    yv = y[valid].to_numpy(dtype=float)

    if len(xv) < 3 or np.std(xv) == 0 or np.std(yv) == 0:
        return {"n": int(len(xv)), "r": None, "r2": None, "slope": None, "intercept": None}

    r = float(np.corrcoef(xv, yv)[0, 1])
    slope, intercept = np.polyfit(xv, yv, 1)
    return {
        "n": int(len(xv)),
        "r": round(r, 3),
        "r2": round(r * r, 3),
        "slope": float(slope),
        "intercept": float(intercept),
    }


def _strength_label(r: float) -> str:
    mag = abs(r)
    direction = "positive" if r > 0 else "negative"
    if mag >= 0.85:
        return f"Very strong {direction}"
    if mag >= 0.65:
        return f"Strong {direction}"
    if mag >= 0.4:
        return f"Moderate {direction}"
    return f"Weak {direction}"


def compute_team_correlation_matrix(enriched_standings: pd.DataFrame) -> pd.DataFrame:
    """Compute Pearson correlation matrix across suitable numerical club variables."""
    cols = [c for c in CORRELATION_VARS if c in enriched_standings.columns]
    if enriched_standings.empty or len(cols) < 2:
        return pd.DataFrame()
    numeric_df = enriched_standings[cols].apply(pd.to_numeric, errors="coerce")
    corr = numeric_df.corr(method="pearson").round(2)
    corr.index = [CORRELATION_VARS[c] for c in cols]
    corr.columns = [CORRELATION_VARS[c] for c in cols]
    return corr


def compute_key_team_relationships(enriched_standings: pd.DataFrame) -> list[dict[str, Any]]:
    """Summarize key team statistical relationships with plain-language meaning."""
    specs = [
        (
            "goals_for",
            "points",
            "Goals Scored vs. Points",
            "Measures how closely higher attacking output tracks league points accumulated.",
        ),
        (
            "goals_against",
            "rank",
            "Goals Conceded vs. Final Rank",
            "A positive correlation means conceding more goals is linked to a higher (worse) rank number.",
        ),
        (
            "goal_difference",
            "points",
            "Goal Difference vs. Points",
            "Shows how strongly overall scoring margin reflects final league points.",
        ),
        (
            "home_points",
            "away_points",
            "Home Points vs. Away Points",
            "Indicates whether strong home clubs also tend to perform strongly away from home.",
        ),
    ]
    rows: list[dict[str, Any]] = []
    for x_col, y_col, label, desc in specs:
        rel = compute_linear_relationship(enriched_standings, x_col, y_col)
        if rel["r"] is not None:
            rows.append(
                {
                    "pair": label,
                    "r": rel["r"],
                    "r2": rel["r2"],
                    "strength": _strength_label(rel["r"]),
                    "n": rel["n"],
                    "meaning": desc,
                }
            )
    return rows


def compute_scoreline_frequency(matches_df: pd.DataFrame, limit: int = 12) -> pd.DataFrame:
    """Return top-N most frequent exact ``Home–Away`` scorelines."""
    if matches_df is None or matches_df.empty:
        return pd.DataFrame(columns=["scoreline", "matches", "pct"])

    scorelines = (
        matches_df["home_goals"].astype(int).astype(str)
        + "–"
        + matches_df["away_goals"].astype(int).astype(str)
    )
    counts = scorelines.value_counts().head(limit)
    total = len(matches_df)
    return pd.DataFrame(
        {
            "scoreline": counts.index.astype(str),
            "matches": counts.values.astype(int),
            "pct": np.round((counts.values / total) * 100.0, 1),
        }
    )


def compute_matchday_halves_trend(matches_df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate 1st-half vs. 2nd-half league goals across matchdays."""
    cols = ["matchday", "first_half_goals", "second_half_goals", "matches"]
    if matches_df is None or matches_df.empty:
        return pd.DataFrame(columns=cols)

    valid = matches_df.dropna(
        subset=["matchday", "halftime_home", "halftime_away", "second_half_home", "second_half_away"]
    ).copy()
    if valid.empty:
        return pd.DataFrame(columns=cols)

    valid["fh"] = valid["halftime_home"].astype(int) + valid["halftime_away"].astype(int)
    valid["sh"] = valid["second_half_home"].astype(int) + valid["second_half_away"].astype(int)
    valid["md"] = valid["matchday"].astype(int)

    grouped = (
        valid.groupby("md", as_index=False)
        .agg(
            first_half_goals=("fh", "sum"),
            second_half_goals=("sh", "sum"),
            matches=("match_id", "count"),
        )
        .sort_values("md")
        .rename(columns={"md": "matchday"})
        .reset_index(drop=True)
    )
    return grouped[cols]


def compute_home_advantage_summary(matches_df: pd.DataFrame) -> dict[str, Any]:
    """Summarize real home advantage indicators from completed matches."""
    outcomes = compute_result_outcome_counts(matches_df)
    halves = compute_halves_summary(matches_df)
    if matches_df is None or matches_df.empty:
        return {"outcomes": outcomes, "halves": halves, "avg_home_g": None, "avg_away_g": None}

    avg_h = round(float(matches_df["home_goals"].mean()), 2)
    avg_a = round(float(matches_df["away_goals"].mean()), 2)
    return {
        "outcomes": outcomes,
        "halves": halves,
        "avg_home_g": avg_h,
        "avg_away_g": avg_a,
        "home_goal_share_pct": round(
            (float(matches_df["home_goals"].sum()) / float(matches_df["total_goals"].sum())) * 100.0,
            1,
        )
        if float(matches_df["total_goals"].sum()) > 0
        else None,
    }


def compute_player_efficiency_outliers(pool_df: pd.DataFrame, limit: int = 10) -> pd.DataFrame:
    """Identify players maintaining strong scoring efficiency per match/90 minutes.

    Focuses strictly on valid single-season players with >= 10 appearances and
    recorded goals/minutes. Flags players below the pool median appearances who
    still produce strong scoring rates.
    """
    if pool_df is None or pool_df.empty:
        return pd.DataFrame()

    valid = pool_df.copy()
    valid["appearances"] = pd.to_numeric(valid["appearances"], errors="coerce")
    valid["goals"] = pd.to_numeric(valid["goals"], errors="coerce")
    valid["minutes"] = pd.to_numeric(valid["minutes"], errors="coerce")
    valid = valid.dropna(subset=["appearances", "goals", "goals_per_appearance"])
    valid = valid[valid["appearances"] >= 10].copy()
    if valid.empty:
        return pd.DataFrame()

    median_apps = float(valid["appearances"].median())
    valid["fewer_apps_flag"] = valid["appearances"] < median_apps
    return (
        valid.sort_values(
            ["goals_per_90", "goals_per_appearance", "goals"],
            ascending=[False, False, False],
            na_position="last",
        )
        .head(limit)
        .reset_index(drop=True)
    )


def generate_automated_findings(
    enriched_standings: pd.DataFrame,
    consistency_df: pd.DataFrame,
    pool_df: pd.DataFrame,
    matches_df: pd.DataFrame,
) -> list[dict[str, str]]:
    """Dynamically synthesize concise, plain-language statistical findings."""
    findings: list[dict[str, str]] = []

    # 1. Team: Goals For vs Points correlation
    gf_pts = compute_linear_relationship(enriched_standings, "goals_for", "points")
    if gf_pts["r"] is not None:
        findings.append(
            {
                "group": "Team Patterns",
                "title": "Scoring output strongly tracks league points",
                "body": (
                    f"Across all {gf_pts['n']} clubs, goals scored and points share a Pearson correlation of "
                    f"r = {gf_pts['r']:.2f} (R² = {gf_pts['r2']:.2f}). Roughly {gf_pts['r2']*100:.0f}% of the "
                    "variation in final points aligns linearly with attacking output."
                ),
            }
        )

    # 2. Team: Home advantage
    if not enriched_standings.empty and "home_minus_away_pts" in enriched_standings.columns:
        ha = enriched_standings.dropna(subset=["home_minus_away_pts"]).sort_values(
            "home_minus_away_pts", ascending=False
        )
        if not ha.empty:
            top_home = ha.iloc[0]
            away_better = ha[ha["home_minus_away_pts"] < 0]
            avg_ha = float(ha["home_minus_away_pts"].mean())
            extra = (
                f" {', '.join(away_better['team'].astype(str).tolist())} actually earned more points away than at home."
                if not away_better.empty
                else " No club earned more points away than at home."
            )
            findings.append(
                {
                    "group": "Team Patterns",
                    "title": f"{top_home['team']} showed the strongest home edge",
                    "body": (
                        f"Clubs averaged {avg_ha:+.1f} more points at home than away. "
                        f"{top_home['team']} led with {int(top_home['home_points'])} home points vs "
                        f"{int(top_home['away_points'])} away ({int(top_home['home_minus_away_pts']):+d}).{extra}"
                    ),
                }
            )

    # 3. Team: Most consistent / longest unbeaten
    if consistency_df is not None and not consistency_df.empty:
        low_std = consistency_df.sort_values(["unbeaten_max", "unbeaten_pct"], ascending=[False, False]).iloc[0]
        findings.append(
            {
                "group": "Team Patterns",
                "title": f"{low_std['team']} posted the longest unbeaten streak",
                "body": (
                    f"{low_std['team']} went {int(low_std['unbeaten_max'])} consecutive league matches without "
                    f"defeat and kept {int(low_std['clean_sheets'])} clean sheets across {int(low_std['matches_logged'])} fixtures."
                ),
            }
        )

    # 4. Player: Appearances vs Goals + efficient fewer-appearance contributor
    if pool_df is not None and not pool_df.empty:
        app_g = compute_linear_relationship(pool_df, "appearances", "goals")
        if app_g["r"] is not None:
            findings.append(
                {
                    "group": "Player Patterns",
                    "title": "Appearances and goals show a positive link",
                    "body": (
                        f"Among {app_g['n']} cached single-season players with both values recorded, "
                        f"appearances and goals correlate at r = {app_g['r']:.2f} (R² = {app_g['r2']:.2f}). "
                        "Reflects partial player coverage alongside leaderboard snapshots."
                    ),
                }
            )

        eff = compute_player_efficiency_outliers(pool_df, limit=15)
        fewer = eff[eff["fewer_apps_flag"]] if not eff.empty else pd.DataFrame()
        if not fewer.empty:
            star = fewer.iloc[0]
            g_rate = f"{float(star['goals_per_90']):.2f} G/90" if pd.notna(star.get("goals_per_90")) else f"{float(star['goals_per_appearance']):.2f} G/app"
            findings.append(
                {
                    "group": "Player Patterns",
                    "title": f"{star['player_name']} scored efficiently in fewer matches",
                    "body": (
                        f"Playing {int(star['appearances'])} appearances (below the active qualifying median), "
                        f"{star['player_name']} ({star['team']}) scored {int(star['goals'])} goals ({g_rate})."
                    ),
                }
            )

    # 5. Match: First half vs Second half + most common scoreline
    if matches_df is not None and not matches_df.empty:
        halves = compute_halves_summary(matches_df)
        if halves["first_half"] is not None and halves["second_half"] is not None and halves["total"]:
            sh_pct = halves["second_half"] / halves["total"] * 100
            fh_pct = halves["first_half"] / halves["total"] * 100
            diff = halves["second_half"] - halves["first_half"]
            findings.append(
                {
                    "group": "Match Patterns",
                    "title": f"Second halves produced {abs(diff)} more goals" if diff >= 0 else f"First halves produced {abs(diff)} more goals",
                    "body": (
                        f"Across {len(matches_df)} matches, {halves['second_half']} goals ({sh_pct:.1f}%) arrived after "
                        f"halftime compared with {halves['first_half']} goals ({fh_pct:.1f}%) in the first half."
                    ),
                }
            )

        scores = compute_scoreline_frequency(matches_df, limit=1)
        if not scores.empty:
            top_sc = scores.iloc[0]
            findings.append(
                {
                    "group": "Match Patterns",
                    "title": f"'{top_sc['scoreline']}' was the most frequent scoreline",
                    "body": (
                        f"The exact Home–Away result {top_sc['scoreline']} occurred {int(top_sc['matches'])} times "
                        f"({top_sc['pct']:.1f}% of all {len(matches_df)} completed matches)."
                    ),
                }
            )

    return findings


def build_all_insights(
    standings: pd.DataFrame,
    fixtures: pd.DataFrame,
    players: pd.DataFrame,
    top_scorers: pd.DataFrame,
    top_assists: pd.DataFrame,
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Assemble every insight frame and dynamic finding in one reusable call."""
    enriched_st = build_enriched_standings(standings)
    consistency_df = compute_form_and_consistency(fixtures, standings)
    matches_df = enrich_matches(fixtures)
    pool_df, flagged_df = build_comparison_pool(players, top_scorers, top_assists, max_appearances=38)

    season_val = (metadata or {}).get("season")
    league_name = ((metadata or {}).get("coverage") or {}).get("league_name") or "Premier League"
    player_meta = ((metadata or {}).get("categories") or {}).get("players") or {}

    return {
        "league_name": league_name,
        "season_label": format_season_label(season_val),
        "paging_current": player_meta.get("paging_current"),
        "paging_total": player_meta.get("paging_total"),
        "enriched_standings": enriched_st,
        "consistency_df": consistency_df,
        "matches_df": matches_df,
        "pool_df": pool_df,
        "flagged_df": flagged_df,
        "corr_matrix": compute_team_correlation_matrix(enriched_st),
        "key_relationships": compute_key_team_relationships(enriched_st),
        "scorelines": compute_scoreline_frequency(matches_df, limit=12),
        "halves_trend": compute_matchday_halves_trend(matches_df),
        "home_advantage": compute_home_advantage_summary(matches_df),
        "player_eff": compute_player_efficiency_outliers(pool_df, limit=10),
        "apps_goals_rel": compute_linear_relationship(pool_df, "appearances", "goals"),
        "findings": generate_automated_findings(enriched_st, consistency_df, pool_df, matches_df),
    }
