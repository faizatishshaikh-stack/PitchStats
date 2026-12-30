"""Interactive white-and-green Plotly chart builders for League Insights.

Reuses ``components.charts.apply_brand_layout`` and locally cached club emblems
from ``services.media_cache``. Every visualization uses verified dataset values.
"""

from __future__ import annotations

from typing import Any

import pandas as pd
import plotly.graph_objects as go

from components.charts import apply_brand_layout
from config.theme import PALETTE
from services.media_cache import get_team_logo_data_uri


def build_attack_defence_per_match_scatter(enriched_df: pd.DataFrame) -> go.Figure:
    """Plot Goals Scored / Match vs. Goals Conceded / Match with real club emblems."""
    df = enriched_df.dropna(subset=["team", "gf_per_match", "ga_per_match"]).copy()
    gf_m = df["gf_per_match"].astype(float)
    ga_m = df["ga_per_match"].astype(float)

    avg_gf_m = float(gf_m.mean())
    avg_ga_m = float(ga_m.mean())

    x_min = max(0.0, float(gf_m.min()) - 0.25)
    x_max = float(gf_m.max()) + 0.28
    y_min = max(0.0, float(ga_m.min()) - 0.25)
    y_max = float(ga_m.max()) + 0.28

    fig = go.Figure()

    # League-average crosshair reference lines
    fig.add_vline(
        x=avg_gf_m,
        line_dash="dash",
        line_color=PALETTE["soft_border"],
        line_width=1.2,
        annotation_text=f"Avg GF/M {avg_gf_m:.2f}",
        annotation_position="top",
        annotation_font={"size": 10, "color": PALETTE["muted_text"]},
    )
    fig.add_hline(
        y=avg_ga_m,
        line_dash="dash",
        line_color=PALETTE["soft_border"],
        line_width=1.2,
        annotation_text=f"Avg GA/M {avg_ga_m:.2f}",
        annotation_position="right",
        annotation_font={"size": 10, "color": PALETTE["muted_text"]},
    )

    logo_w = (x_max - x_min) * 0.088
    logo_h = (y_max - y_min) * 0.092

    images: list[dict[str, Any]] = []
    for _, row in df.iterrows():
        tid = int(row["team_id"]) if pd.notna(row.get("team_id")) else None
        images.append(
            {
                "source": get_team_logo_data_uri(tid, str(row["team"])),
                "xref": "x",
                "yref": "y",
                "x": float(row["gf_per_match"]),
                "y": float(row["ga_per_match"]),
                "sizex": logo_w,
                "sizey": logo_h,
                "xanchor": "center",
                "yanchor": "middle",
                "sizing": "contain",
                "layer": "above",
                "opacity": 0.96,
            }
        )

    custom = df[["rank", "goals_for", "goals_against", "goal_difference", "points"]].fillna(0).values
    fig.add_trace(
        go.Scatter(
            x=gf_m,
            y=ga_m,
            mode="markers",
            text=df["team"].astype(str),
            marker={"size": 24, "color": "rgba(23, 107, 58, 0.01)"},
            customdata=custom,
            hovertemplate=(
                "<b>%{text}</b> (Rank #%{customdata[0]:.0f})<br>"
                "Scored/Match: %{x:.2f} (%{customdata[1]:.0f} GF)<br>"
                "Conceded/Match: %{y:.2f} (%{customdata[2]:.0f} GA)<br>"
                "GD: %{customdata[3]:+.0f} &nbsp;|&nbsp; Points: %{customdata[4]:.0f}"
                "<extra></extra>"
            ),
            showlegend=False,
        )
    )

    fig.add_annotation(
        x=x_max - 0.04,
        y=y_min + 0.08,
        text="Strong Attack · Tight Defence",
        showarrow=False,
        xanchor="right",
        font={"size": 10, "color": PALETTE["primary_green"]},
        bgcolor=PALETTE["light_green"],
        bordercolor=PALETTE["border"],
        borderwidth=1,
        borderpad=4,
    )

    apply_brand_layout(fig)
    fig.update_layout(
        height=420,
        margin={"l": 52, "r": 58, "t": 26, "b": 46},
        images=images,
        xaxis={"title": "Goals Scored per Match", "range": [x_min, x_max]},
        yaxis={"title": "Goals Conceded per Match (lower is better)", "range": [y_max, y_min]},
    )
    return fig


def build_gf_ga_grouped_bar(
    enriched_df: pd.DataFrame,
    sort_col: str = "goal_difference",
) -> go.Figure:
    """Compare Goals Scored vs. Goals Conceded across all 20 clubs."""
    ascending = sort_col == "goals_against"
    df = enriched_df.dropna(subset=["team", "goals_for", "goals_against"]).sort_values(
        sort_col, ascending=ascending
    ).copy()

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=df["team"].astype(str),
            y=df["goals_for"].astype(int),
            name="Goals For (GF)",
            marker={"color": PALETTE["primary_green"]},
            customdata=df[["gf_per_match", "rank"]].fillna(0).values,
            hovertemplate=(
                "<b>%{x}</b> (Rank #%{customdata[1]:.0f})<br>"
                "Goals For: %{y} (%{customdata[0]:.2f}/match)<extra></extra>"
            ),
        )
    )
    fig.add_trace(
        go.Bar(
            x=df["team"].astype(str),
            y=df["goals_against"].astype(int),
            name="Goals Against (GA)",
            marker={"color": "#A6CEB6"},
            customdata=df[["ga_per_match", "rank"]].fillna(0).values,
            hovertemplate=(
                "<b>%{x}</b> (Rank #%{customdata[1]:.0f})<br>"
                "Goals Against: %{y} (%{customdata[0]:.2f}/match)<extra></extra>"
            ),
        )
    )

    apply_brand_layout(fig)
    fig.update_layout(
        barmode="group",
        bargap=0.22,
        bargroupgap=0.06,
        height=420,
        margin={"l": 46, "r": 16, "t": 34, "b": 100},
        xaxis={
            "tickangle": -40,
            "gridcolor": "rgba(0,0,0,0)",
            "tickfont": {"size": 10.5, "color": PALETTE["dark_text"]},
        },
        yaxis={"title": "Goals", "rangemode": "tozero"},
    )
    return fig


def build_home_away_grouped_bar(
    enriched_df: pd.DataFrame,
    metric: str = "points",
) -> go.Figure:
    """Compare Home vs. Away totals (``points``, ``wins``, or ``goals``) by club."""
    metric_map = {
        "points": ("home_points", "away_points", "Points"),
        "wins": ("home_wins", "away_wins", "Wins"),
        "goals": ("home_goals_for", "away_goals_for", "Goals Scored"),
    }
    home_col, away_col, y_label = metric_map.get(metric, metric_map["points"])

    df = enriched_df.dropna(subset=["team", home_col, away_col]).copy()
    df["_total"] = df[home_col].astype(float) + df[away_col].astype(float)
    df = df.sort_values("_total", ascending=False)

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=df["team"].astype(str),
            y=df[home_col].astype(int),
            name=f"Home {y_label}",
            marker={"color": PALETTE["primary_green"]},
            hovertemplate=f"<b>%{{x}}</b><br>Home {y_label}: %{{y}}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            x=df["team"].astype(str),
            y=df[away_col].astype(int),
            name=f"Away {y_label}",
            marker={"color": "#A6CEB6"},
            hovertemplate=f"<b>%{{x}}</b><br>Away {y_label}: %{{y}}<extra></extra>",
        )
    )

    apply_brand_layout(fig)
    fig.update_layout(
        barmode="group",
        bargap=0.24,
        bargroupgap=0.06,
        height=390,
        margin={"l": 46, "r": 16, "t": 34, "b": 100},
        xaxis={
            "tickangle": -40,
            "gridcolor": "rgba(0,0,0,0)",
            "tickfont": {"size": 10.5, "color": PALETTE["dark_text"]},
        },
        yaxis={"title": y_label, "rangemode": "tozero"},
    )
    return fig


def build_home_away_diff_bar(enriched_df: pd.DataFrame) -> go.Figure:
    """Plot diverging horizontal bars showing Home Points minus Away Points."""
    df = enriched_df.dropna(subset=["team", "home_minus_away_pts"]).sort_values(
        "home_minus_away_pts", ascending=True
    ).copy()

    vals = df["home_minus_away_pts"].astype(int)
    colors = [
        PALETTE["primary_green"] if v > 0 else (PALETTE["muted_text"] if v < 0 else PALETTE["soft_border"])
        for v in vals
    ]

    custom = df[["home_points", "away_points"]].fillna(0).values
    fig = go.Figure(
        go.Bar(
            x=vals,
            y=df["team"].astype(str),
            orientation="h",
            marker={"color": colors},
            text=[f"{v:+d}" for v in vals],
            textposition="outside",
            textfont={"size": 10, "color": PALETTE["dark_text"]},
            customdata=custom,
            hovertemplate=(
                "<b>%{y}</b><br>"
                "Home − Away: %{x:+d} pts<br>"
                "Home: %{customdata[0]:.0f} &nbsp;|&nbsp; Away: %{customdata[1]:.0f}"
                "<extra></extra>"
            ),
            showlegend=False,
        )
    )

    max_abs = max(6, int(vals.abs().max()) + 4)
    apply_brand_layout(fig)
    fig.update_layout(
        height=460,
        margin={"l": 12, "r": 20, "t": 18, "b": 44},
        xaxis={
            "title": "Home Points − Away Points",
            "range": [-max_abs, max_abs],
            "zeroline": True,
            "zerolinecolor": PALETTE["dark_text"],
            "zerolinewidth": 1.1,
        },
        yaxis={
            "automargin": True,
            "gridcolor": "rgba(0,0,0,0)",
            "tickfont": {"size": 10.5, "color": PALETTE["dark_text"]},
        },
    )
    return fig


def build_half_season_dumbbell(consistency_df: pd.DataFrame) -> go.Figure:
    """Compare First-Half Points (MD 1–19) vs. Second-Half Points (MD 20–38)."""
    df = consistency_df.dropna(subset=["team", "first_half_pts", "second_half_pts"]).sort_values(
        "rank", ascending=False
    ).copy()

    fig = go.Figure()

    # Connecting segments
    for _, row in df.iterrows():
        fig.add_trace(
            go.Scatter(
                x=[int(row["first_half_pts"]), int(row["second_half_pts"])],
                y=[str(row["team"]), str(row["team"])],
                mode="lines",
                line={"color": PALETTE["soft_border"], "width": 2.2},
                hoverinfo="skip",
                showlegend=False,
            )
        )

    fig.add_trace(
        go.Scatter(
            x=df["first_half_pts"].astype(int),
            y=df["team"].astype(str),
            mode="markers",
            name="1st Half (MD 1–19)",
            marker={"size": 9, "color": "#A6CEB6", "line": {"color": PALETTE["primary_green"], "width": 1}},
            hovertemplate="<b>%{y}</b><br>1st Half (MD 1–19): %{x} pts<extra></extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=df["second_half_pts"].astype(int),
            y=df["team"].astype(str),
            mode="markers",
            name="2nd Half (MD 20–38)",
            marker={"size": 9.5, "color": PALETTE["primary_green"], "line": {"color": PALETTE["white"], "width": 1}},
            customdata=df[["pts_swing"]].fillna(0).values,
            hovertemplate=(
                "<b>%{y}</b><br>"
                "2nd Half (MD 20–38): %{x} pts<br>"
                "Swing: %{customdata[0]:+.0f} pts<extra></extra>"
            ),
        )
    )

    apply_brand_layout(fig)
    fig.update_layout(
        height=490,
        margin={"l": 12, "r": 18, "t": 34, "b": 44},
        xaxis={"title": "Points Earned", "rangemode": "tozero"},
        yaxis={
            "automargin": True,
            "gridcolor": PALETTE["border"],
            "tickfont": {"size": 10.5, "color": PALETTE["dark_text"]},
        },
    )
    return fig


def build_match_goals_histogram(goals_dist_df: pd.DataFrame) -> go.Figure:
    """Plot frequency distribution of total goals scored in each completed match."""
    fig = go.Figure(
        go.Bar(
            x=goals_dist_df["total_goals"].astype(int),
            y=goals_dist_df["matches"].astype(int),
            marker={"color": PALETTE["primary_green"], "line": {"width": 0}},
            text=goals_dist_df["matches"].astype(int).astype(str),
            textposition="outside",
            textfont={"size": 10.5, "color": PALETTE["dark_text"]},
            hovertemplate="<b>%{x} total goals</b><br>Matches: %{y}<extra></extra>",
            showlegend=False,
        )
    )
    max_y = int(goals_dist_df["matches"].max()) if not goals_dist_df.empty else 10
    apply_brand_layout(fig)
    fig.update_layout(
        height=340,
        bargap=0.22,
        margin={"l": 46, "r": 18, "t": 22, "b": 44},
        xaxis={"title": "Total Goals in Match", "dtick": 1, "gridcolor": "rgba(0,0,0,0)"},
        yaxis={"title": "Number of Matches", "range": [0, max_y + 16]},
    )
    return fig


def build_matchday_home_away_stacked_bar(trend_df: pd.DataFrame) -> go.Figure:
    """Plot stacked Home vs. Away goals scored on each matchday."""
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=trend_df["matchday"].astype(int),
            y=trend_df["home_goals"].astype(int),
            name="Home Goals",
            marker={"color": PALETTE["primary_green"]},
            hovertemplate="<b>Matchday %{x}</b><br>Home Goals: %{y}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            x=trend_df["matchday"].astype(int),
            y=trend_df["away_goals"].astype(int),
            name="Away Goals",
            marker={"color": "#A6CEB6"},
            hovertemplate="<b>Matchday %{x}</b><br>Away Goals: %{y}<extra></extra>",
        )
    )
    apply_brand_layout(fig)
    fig.update_layout(
        barmode="stack",
        bargap=0.26,
        height=340,
        margin={"l": 46, "r": 18, "t": 34, "b": 44},
        xaxis={"title": "Matchday", "dtick": 5, "gridcolor": "rgba(0,0,0,0)"},
        yaxis={"title": "Total Goals", "rangemode": "tozero"},
    )
    return fig
