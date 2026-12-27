"""Interactive white-and-green Plotly chart builders for Match Analysis."""

from __future__ import annotations

from html import escape
from typing import Any

import pandas as pd
import plotly.graph_objects as go

from components.charts import apply_brand_layout
from config.theme import PALETTE


def build_match_outcomes_bar(outcomes: dict[str, Any]) -> go.Figure:
    """Plot Home Wins vs. Away Wins vs. Draws with counts and percentages."""
    labels = ["Home Wins", "Away Wins", "Draws"]
    counts = [outcomes["home_wins"], outcomes["away_wins"], outcomes["draws"]]
    pcts = [outcomes["home_pct"], outcomes["away_pct"], outcomes["draw_pct"]]
    colors = [PALETTE["primary_green"], "#7BB894", PALETTE["soft_border"]]

    fig = go.Figure(
        go.Bar(
            x=labels,
            y=counts,
            marker={"color": colors, "line": {"width": 0}},
            text=[f"{c} ({p:.1f}%)" for c, p in zip(counts, pcts)],
            textposition="outside",
            textfont={"size": 11, "color": PALETTE["dark_text"]},
            hovertemplate="<b>%{x}</b><br>Matches: %{y}<extra></extra>",
            showlegend=False,
        )
    )
    max_y = max(counts, default=1) * 1.24
    apply_brand_layout(fig)
    fig.update_layout(
        height=340,
        bargap=0.38,
        margin={"l": 46, "r": 18, "t": 22, "b": 42},
        xaxis={"gridcolor": "rgba(0,0,0,0)"},
        yaxis={"title": "Number of Matches", "range": [0, max_y]},
    )
    return fig


def build_highest_scoring_matches_bar(top_matches_df: pd.DataFrame) -> go.Figure:
    """Plot horizontal stacked bar of the highest-scoring matches (Home + Away goals)."""
    df = top_matches_df.copy().iloc[::-1].reset_index(drop=True)
    labels = [
        f"{r['home_team']} {int(r['home_goals'])}–{int(r['away_goals'])} {r['away_team']} (MD {int(r['matchday'])})"
        for _, r in df.iterrows()
    ]

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=df["home_goals"].astype(int),
            y=labels,
            name="Home Goals",
            orientation="h",
            marker={"color": PALETTE["primary_green"]},
            hovertemplate="<b>%{y}</b><br>Home Goals: %{x}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            x=df["away_goals"].astype(int),
            y=labels,
            name="Away Goals",
            orientation="h",
            marker={"color": "#A6CEB6"},
            text=df["total_goals"].astype(int).astype(str),
            textposition="outside",
            textfont={"size": 10.5, "color": PALETTE["dark_text"]},
            hovertemplate="<b>%{y}</b><br>Away Goals: %{x}<extra></extra>",
        )
    )

    max_x = int(df["total_goals"].max()) + 2 if not df.empty else 10
    apply_brand_layout(fig)
    fig.update_layout(
        barmode="stack",
        bargap=0.28,
        height=390,
        margin={"l": 16, "r": 28, "t": 34, "b": 42},
        xaxis={"title": "Total Goals", "range": [0, max_x], "dtick": 1},
        yaxis={
            "automargin": True,
            "gridcolor": "rgba(0,0,0,0)",
            "tickfont": {"size": 9.8, "color": PALETTE["dark_text"]},
        },
    )
    return fig


def build_selected_match_halves_chart(match_row: dict[str, Any]) -> go.Figure:
    """Compare Home vs. Away goals across 1st Half, 2nd Half, and Full Time."""
    home = str(match_row["home_team"])
    away = str(match_row["away_team"])
    has_halves = pd.notna(match_row.get("halftime_home")) and pd.notna(match_row.get("halftime_away"))

    if has_halves:
        periods = ["1st Half", "2nd Half", "Full Time"]
        h_vals = [
            int(match_row["halftime_home"]),
            int(match_row["second_half_home"]),
            int(match_row["home_goals"]),
        ]
        a_vals = [
            int(match_row["halftime_away"]),
            int(match_row["second_half_away"]),
            int(match_row["away_goals"]),
        ]
    else:
        periods = ["Full Time"]
        h_vals = [int(match_row["home_goals"])]
        a_vals = [int(match_row["away_goals"])]

    esc_home, esc_away = escape(home), escape(away)
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=periods,
            y=h_vals,
            name=f"{home} (H)",
            marker={"color": PALETTE["primary_green"]},
            text=[str(v) for v in h_vals],
            textposition="outside",
            textfont={"size": 11, "color": PALETTE["dark_text"]},
            hovertemplate=f"<b>{esc_home}</b><br>%{{x}}: %{{y}} goals<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            x=periods,
            y=a_vals,
            name=f"{away} (A)",
            marker={"color": "#A6CEB6"},
            text=[str(v) for v in a_vals],
            textposition="outside",
            textfont={"size": 11, "color": PALETTE["muted_text"]},
            hovertemplate=f"<b>{esc_away}</b><br>%{{x}}: %{{y}} goals<extra></extra>",
        )
    )

    max_y = max(max(h_vals), max(a_vals), 1) + 1.5
    apply_brand_layout(fig)
    fig.update_layout(
        barmode="group",
        bargap=0.34,
        bargroupgap=0.1,
        height=300,
        margin={"l": 42, "r": 16, "t": 34, "b": 40},
        xaxis={"gridcolor": "rgba(0,0,0,0)"},
        yaxis={"title": "Goals", "range": [0, max_y], "dtick": 1},
    )
    return fig


def build_match_vs_season_avg_chart(
    match_row: dict[str, Any],
    home_ctx: dict[str, Any],
    away_ctx: dict[str, Any],
) -> go.Figure:
    """Compare each club's goals in this fixture vs. its season venue average."""
    home = str(match_row["home_team"])
    away = str(match_row["away_team"])
    h_avg = home_ctx.get("venue_avg_gf")
    a_avg = away_ctx.get("venue_avg_gf")

    labels = [f"{home} (H)", f"{away} (A)"]
    actuals = [float(match_row["home_goals"]), float(match_row["away_goals"])]
    avgs = [float(h_avg) if h_avg is not None else 0.0, float(a_avg) if a_avg is not None else 0.0]

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=labels,
            y=actuals,
            name="This Match",
            marker={"color": PALETTE["primary_green"]},
            text=[f"{int(v)}" for v in actuals],
            textposition="outside",
            textfont={"size": 11, "color": PALETTE["dark_text"]},
            hovertemplate="<b>%{x}</b><br>Goals in Match: %{y:.0f}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            x=labels,
            y=avgs,
            name="Season Venue Avg GF",
            marker={"color": "#A6CEB6"},
            text=[f"{v:.2f}" if v > 0 else "—" for v in avgs],
            textposition="outside",
            textfont={"size": 11, "color": PALETTE["muted_text"]},
            hovertemplate="<b>%{x}</b><br>Season Venue Avg: %{y:.2f}/match<extra></extra>",
        )
    )

    max_y = max(max(actuals), max(avgs), 1.0) * 1.28
    apply_brand_layout(fig)
    fig.update_layout(
        barmode="group",
        bargap=0.34,
        bargroupgap=0.1,
        height=300,
        margin={"l": 42, "r": 16, "t": 34, "b": 40},
        xaxis={"gridcolor": "rgba(0,0,0,0)"},
        yaxis={"title": "Goals", "range": [0, max_y]},
    )
    return fig
