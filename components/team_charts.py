"""Interactive white-and-green Plotly chart builders for Team Analytics."""

from __future__ import annotations

from html import escape
from typing import Any

import pandas as pd
import plotly.graph_objects as go

from components.charts import apply_brand_layout
from config.theme import PALETTE


def build_team_vs_league_chart(
    standing: dict[str, Any],
    league_avgs: dict[str, float],
    basis: str = "per_match",
) -> go.Figure:
    """Compare selected club attacking and defensive metrics against league average."""
    team_name = str(standing.get("team", "Club"))
    if basis == "per_match":
        categories = ["Goals Scored / Match", "Goals Conceded / Match"]
        club_vals = [float(standing["gf_per_match"]), float(standing["ga_per_match"])]
        avg_vals = [league_avgs["avg_gf_m"], league_avgs["avg_ga_m"]]
        y_title = "Goals per Match"
        fmt = ".2f"
    else:
        categories = ["Goals Scored (Total)", "Goals Conceded (Total)"]
        club_vals = [float(standing["goals_for"]), float(standing["goals_against"])]
        avg_vals = [league_avgs["avg_gf"], league_avgs["avg_ga"]]
        y_title = "Total Goals"
        fmt = ".1f"

    esc_team = escape(team_name)
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=categories,
            y=club_vals,
            name=team_name,
            marker={"color": PALETTE["primary_green"]},
            text=[f"{v:{fmt}}" for v in club_vals],
            textposition="outside",
            textfont={"size": 11, "color": PALETTE["dark_text"]},
            hovertemplate=f"<b>{esc_team}</b><br>%{{x}}: %{{y:{fmt}}}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            x=categories,
            y=avg_vals,
            name="League Average",
            marker={"color": "#A6CEB6"},
            text=[f"{v:{fmt}}" for v in avg_vals],
            textposition="outside",
            textfont={"size": 11, "color": PALETTE["muted_text"]},
            hovertemplate=f"<b>League Average</b><br>%{{x}}: %{{y:{fmt}}}<extra></extra>",
        )
    )

    max_y = max(max(club_vals), max(avg_vals), 1.0) * 1.22
    apply_brand_layout(fig)
    fig.update_layout(
        barmode="group",
        bargap=0.32,
        bargroupgap=0.1,
        height=330,
        margin={"l": 48, "r": 20, "t": 34, "b": 42},
        xaxis={"gridcolor": "rgba(0,0,0,0)"},
        yaxis={"title": y_title, "range": [0, max_y]},
    )
    return fig


def build_team_match_margin_bar(history_df: pd.DataFrame) -> go.Figure:
    """Plot match-by-match goal difference across all completed club fixtures."""
    df = history_df.copy()
    colors = [
        PALETTE["primary_green"] if gd > 0 else ("#697669" if gd < 0 else PALETTE["soft_border"])
        for gd in df["goal_diff"].astype(int)
    ]
    # Give draws a tiny visible zero-line marker via hover + GF/GA trace
    custom = df[["opponent", "venue", "score_label", "result", "date_label", "matchday"]].values

    fig = go.Figure(
        go.Bar(
            x=df["match_num"].astype(int),
            y=df["goal_diff"].astype(int),
            marker={"color": colors, "line": {"width": 0}},
            customdata=custom,
            hovertemplate=(
                "<b>Match %{x} (MD %{customdata[5]})</b> · %{customdata[4]}<br>"
                "vs %{customdata[0]} (%{customdata[1]})<br>"
                "Score: %{customdata[2]} (%{customdata[3]}) &nbsp;|&nbsp; GD: %{y:+d}"
                "<extra></extra>"
            ),
            showlegend=False,
        )
    )

    max_abs = max(3, int(df["goal_diff"].abs().max()) + 1)
    apply_brand_layout(fig)
    fig.update_layout(
        height=330,
        bargap=0.22,
        margin={"l": 46, "r": 18, "t": 22, "b": 44},
        xaxis={"title": "Match Number (Chronological)", "dtick": 5, "gridcolor": "rgba(0,0,0,0)"},
        yaxis={
            "title": "Goal Margin (GF − GA)",
            "range": [-max_abs, max_abs],
            "zeroline": True,
            "zerolinecolor": PALETTE["dark_text"],
            "zerolinewidth": 1.1,
        },
    )
    return fig


def build_team_home_away_chart(
    standing: dict[str, Any],
    mode: str = "scoring",
) -> go.Figure:
    """Compare Home vs. Away totals for one club (``scoring`` or ``results``)."""
    if mode == "results":
        labels = ["Wins", "Draws", "Losses"]
        home_vals = [int(standing["home_wins"]), int(standing["home_draws"]), int(standing["home_losses"])]
        away_vals = [int(standing["away_wins"]), int(standing["away_draws"]), int(standing["away_losses"])]
        y_title = "Matches"
    else:
        labels = ["Goals For", "Goals Against", "Points"]
        home_vals = [
            int(standing["home_goals_for"]),
            int(standing["home_goals_against"]),
            int(standing["home_points"]),
        ]
        away_vals = [
            int(standing["away_goals_for"]),
            int(standing["away_goals_against"]),
            int(standing["away_points"]),
        ]
        y_title = "Count"

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=labels,
            y=home_vals,
            name="Home",
            marker={"color": PALETTE["primary_green"]},
            text=[str(v) for v in home_vals],
            textposition="outside",
            textfont={"size": 11, "color": PALETTE["dark_text"]},
            hovertemplate="<b>Home</b><br>%{x}: %{y}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            x=labels,
            y=away_vals,
            name="Away",
            marker={"color": "#A6CEB6"},
            text=[str(v) for v in away_vals],
            textposition="outside",
            textfont={"size": 11, "color": PALETTE["muted_text"]},
            hovertemplate="<b>Away</b><br>%{x}: %{y}<extra></extra>",
        )
    )

    max_y = max(max(home_vals), max(away_vals), 1) * 1.2
    apply_brand_layout(fig)
    fig.update_layout(
        barmode="group",
        bargap=0.3,
        bargroupgap=0.1,
        height=320,
        margin={"l": 46, "r": 18, "t": 34, "b": 40},
        xaxis={"gridcolor": "rgba(0,0,0,0)"},
        yaxis={"title": y_title, "range": [0, max_y]},
    )
    return fig


def build_team_points_progression_chart(
    history_df: pd.DataFrame,
    league_avg_curve: pd.DataFrame,
    team_name: str,
) -> go.Figure:
    """Plot chronological cumulative points vs. the 20-club league average."""
    fig = go.Figure()

    if league_avg_curve is not None and not league_avg_curve.empty:
        fig.add_trace(
            go.Scatter(
                x=league_avg_curve["match_num"].astype(int),
                y=league_avg_curve["avg_cum_points"].astype(float),
                name="League Average",
                mode="lines",
                line={"color": "#697669", "width": 1.6, "dash": "dash"},
                hovertemplate="Match %{x} — League Avg: %{y:.1f} pts<extra></extra>",
            )
        )

    esc_team = escape(team_name)
    custom = history_df[["opponent", "venue", "score_label", "result", "points", "date_label", "matchday"]].values
    fig.add_trace(
        go.Scatter(
            x=history_df["match_num"].astype(int),
            y=history_df["cumulative_points"].astype(int),
            name=team_name,
            mode="lines+markers",
            line={"color": PALETTE["primary_green"], "width": 2.5},
            marker={"size": 5.5, "color": PALETTE["primary_green"]},
            customdata=custom,
            hovertemplate=(
                f"<b>{esc_team}</b> · Match %{{x}} (MD %{{customdata[6]}})<br>"
                "vs %{customdata[0]} (%{customdata[1]}) — %{customdata[2]} (%{customdata[3]})<br>"
                "Match Pts: +%{customdata[4]} &nbsp;|&nbsp; Total: <b>%{y} pts</b>"
                "<extra></extra>"
            ),
        )
    )

    apply_brand_layout(fig)
    fig.update_layout(
        height=340,
        margin={"l": 48, "r": 22, "t": 34, "b": 46},
        xaxis={
            "title": "Match Number (Chronological)",
            "dtick": 5,
            "gridcolor": "rgba(0,0,0,0)",
        },
        yaxis={"title": "Cumulative Points", "rangemode": "tozero"},
    )
    return fig
