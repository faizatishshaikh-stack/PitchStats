"""Branded Plotly theme helper, reusable chart builders, and empty chart frames.

Every chart strictly enforces the white-and-green editorial visual system and
renders only verified dataset values. Cached club emblems are embedded via base64
data URIs so charts work offline with zero live CDN requests.
"""

from __future__ import annotations

from html import escape
from typing import Any

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from config.theme import FONT_FAMILY, PALETTE, PLOTLY_COLORWAY
from services.media_cache import get_team_logo_data_uri, get_team_logo_path


def get_plotly_layout_defaults() -> dict[str, Any]:
    """Return baseline Plotly layout options aligned with the brand palette."""
    return {
        "colorway": PLOTLY_COLORWAY,
        "font": {"family": FONT_FAMILY, "color": PALETTE["dark_text"], "size": 12},
        "paper_bgcolor": PALETTE["white"],
        "plot_bgcolor": PALETTE["white"],
        "margin": {"l": 48, "r": 22, "t": 34, "b": 44},
        "xaxis": {
            "gridcolor": PALETTE["border"],
            "linecolor": PALETTE["soft_border"],
            "zerolinecolor": PALETTE["border"],
            "tickfont": {"color": PALETTE["muted_text"], "size": 11},
            "title_font": {"color": PALETTE["muted_text"], "size": 12},
        },
        "yaxis": {
            "gridcolor": PALETTE["border"],
            "linecolor": PALETTE["soft_border"],
            "zerolinecolor": PALETTE["border"],
            "tickfont": {"color": PALETTE["muted_text"], "size": 11},
            "title_font": {"color": PALETTE["muted_text"], "size": 12},
        },
        "legend": {
            "bgcolor": PALETTE["white"],
            "bordercolor": PALETTE["border"],
            "borderwidth": 1,
            "font": {"color": PALETTE["dark_text"], "size": 11},
            "orientation": "h",
            "yanchor": "bottom",
            "y": 1.02,
            "xanchor": "right",
            "x": 1.0,
        },
        "hoverlabel": {
            "bgcolor": PALETTE["white"],
            "bordercolor": PALETTE["primary_green"],
            "font": {"color": PALETTE["dark_text"], "family": FONT_FAMILY, "size": 12},
        },
    }


def apply_brand_layout(fig: go.Figure, title: str | None = None) -> go.Figure:
    """Apply the white-and-green styling defaults to any Plotly figure."""
    layout_kwargs = get_plotly_layout_defaults()
    if title:
        layout_kwargs["title"] = {
            "text": title,
            "font": {"size": 14, "color": PALETTE["dark_text"]},
            "x": 0.0,
            "xanchor": "left",
        }
    fig.update_layout(**layout_kwargs)
    return fig


def render_plotly_chart(fig: go.Figure, key: str | None = None) -> None:
    """Display a Plotly figure with clean minimal chrome."""
    st.plotly_chart(
        fig,
        width="stretch",
        config={"displayModeBar": False},
        key=key,
    )


def build_team_goals_scatter(standings_df: pd.DataFrame) -> go.Figure:
    """Build an interactive Goals For vs. Goals Against scatter plot with club emblems."""
    df = standings_df.dropna(subset=["team", "goals_for", "goals_against", "points"]).copy()
    gf = df["goals_for"].astype(float)
    ga = df["goals_against"].astype(float)

    axis_min = max(0, int(min(gf.min(), ga.min())) - 8)
    axis_max = int(max(gf.max(), ga.max())) + 8
    span = max(1, axis_max - axis_min)
    logo_size_data = span * 0.088

    fig = go.Figure()

    # Hairline break-even reference line (Goals For = Goals Against)
    fig.add_trace(
        go.Scatter(
            x=[axis_min, axis_max],
            y=[axis_min, axis_max],
            mode="lines",
            line={"color": PALETTE["soft_border"], "width": 1.2, "dash": "dash"},
            hoverinfo="skip",
            showlegend=False,
        )
    )

    # Quadrant guide annotation (subtle editorial cue)
    fig.add_annotation(
        x=axis_max - span * 0.03,
        y=axis_min + span * 0.05,
        text="Stronger Attack · Tighter Defence",
        showarrow=False,
        xanchor="right",
        font={"size": 10, "color": PALETTE["primary_green"]},
        bgcolor=PALETTE["light_green"],
        bordercolor=PALETTE["border"],
        borderwidth=1,
        borderpad=4,
    )

    images: list[dict[str, Any]] = []
    fallback_mask: list[bool] = []
    for _, row in df.iterrows():
        tid = int(row["team_id"]) if pd.notna(row.get("team_id")) else None
        team_name = str(row["team"])
        has_real_logo = get_team_logo_path(tid) is not None
        fallback_mask.append(not has_real_logo)
        images.append(
            {
                "source": get_team_logo_data_uri(tid, team_name),
                "xref": "x",
                "yref": "y",
                "x": float(row["goals_for"]),
                "y": float(row["goals_against"]),
                "sizex": logo_size_data,
                "sizey": logo_size_data,
                "xanchor": "center",
                "yanchor": "middle",
                "sizing": "contain",
                "layer": "above",
                "opacity": 0.96,
            }
        )

    custom = df[["rank", "points", "goal_difference", "matches_played"]].fillna(0).values

    # Transparent hover target layer aligned exactly under each club emblem
    fig.add_trace(
        go.Scatter(
            x=gf,
            y=ga,
            mode="markers",
            text=df["team"].astype(str),
            marker={
                "size": 24,
                "color": "rgba(23, 107, 58, 0.01)",
                "line": {"width": 0},
            },
            customdata=custom,
            hovertemplate=(
                "<b>%{text}</b><br>"
                "Rank: #%{customdata[0]:.0f} &nbsp;|&nbsp; Points: %{customdata[1]:.0f}<br>"
                "Goals For: %{x:.0f} &nbsp;|&nbsp; Goals Against: %{y:.0f}<br>"
                "Goal Diff: %{customdata[2]:+.0f} (%{customdata[3]:.0f} MP)"
                "<extra></extra>"
            ),
            showlegend=False,
        )
    )

    apply_brand_layout(fig)
    fig.update_layout(
        height=405,
        margin={"l": 50, "r": 20, "t": 16, "b": 46},
        images=images,
        xaxis={
            "title": "Goals For (Attacking Output)",
            "range": [axis_min, axis_max],
            "gridcolor": PALETTE["border"],
            "linecolor": PALETTE["soft_border"],
        },
        yaxis={
            "title": "Goals Against (lower is better)",
            "range": [axis_max, axis_min],
            "gridcolor": PALETTE["border"],
            "linecolor": PALETTE["soft_border"],
        },
    )
    return fig


def build_team_points_bar(standings_df: pd.DataFrame) -> go.Figure:
    """Build a crisp horizontal bar chart ranking clubs by points with subtle green tiers."""
    df = standings_df.dropna(subset=["team", "points"]).sort_values(
        ["points", "goal_difference"], ascending=[True, True]
    ).copy()

    ranks = pd.to_numeric(df["rank"], errors="coerce").fillna(99)
    colors: list[str] = []
    for r in ranks:
        if r <= 4:
            colors.append(PALETTE["primary_green"])
        elif r <= 7:
            colors.append(PALETTE["secondary_green"])
        elif r <= 17:
            colors.append("#7BB894")
        else:
            colors.append(PALETTE["soft_border"])

    custom = df[["rank", "goal_difference", "goals_for", "goals_against"]].fillna(0).values

    images: list[dict[str, Any]] = []
    for _, row in df.iterrows():
        tid = int(row["team_id"]) if pd.notna(row.get("team_id")) else None
        team_name = str(row["team"])
        images.append(
            {
                "source": get_team_logo_data_uri(tid, team_name),
                "xref": "x",
                "yref": "y",
                "x": -3.2,
                "y": team_name,
                "sizex": 4.2,
                "sizey": 0.72,
                "xanchor": "center",
                "yanchor": "middle",
                "sizing": "contain",
                "layer": "above",
            }
        )

    fig = go.Figure(
        go.Bar(
            x=df["points"].astype(int),
            y=df["team"].astype(str),
            orientation="h",
            marker={"color": colors, "line": {"width": 0}},
            text=df["points"].astype(int).astype(str),
            textposition="outside",
            textfont={"size": 10.5, "color": PALETTE["dark_text"]},
            customdata=custom,
            hovertemplate=(
                "<b>%{y}</b> (Rank #%{customdata[0]:.0f})<br>"
                "Points: %{x}<br>"
                "GD: %{customdata[1]:+.0f} (GF %{customdata[2]:.0f} / GA %{customdata[3]:.0f})"
                "<extra></extra>"
            ),
            showlegend=False,
        )
    )

    max_pts = int(df["points"].max())
    apply_brand_layout(fig)
    fig.update_layout(
        height=440,
        margin={"l": 12, "r": 24, "t": 14, "b": 42},
        images=images,
        xaxis={
            "title": "Total Points",
            "range": [-7, max_pts + 10],
            "gridcolor": PALETTE["border"],
            "linecolor": PALETTE["soft_border"],
            "zeroline": True,
            "zerolinecolor": PALETTE["soft_border"],
            "zerolinewidth": 1,
        },
        yaxis={
            "automargin": True,
            "gridcolor": "rgba(0,0,0,0)",
            "linecolor": "rgba(0,0,0,0)",
            "tickfont": {"size": 10.5, "color": PALETTE["dark_text"]},
        },
    )
    return fig


def build_scoring_trend_chart(
    trend_df: pd.DataFrame,
    season_avg_gpm: float | None = None,
) -> go.Figure:
    """Build an interactive Goals per Match trend chart across matchdays."""
    fig = go.Figure()

    custom = trend_df[["total_goals", "matches", "home_goals", "away_goals"]].values
    fig.add_trace(
        go.Bar(
            x=trend_df["matchday"],
            y=trend_df["goals_per_match"],
            name="Goals / Match",
            marker={"color": "#A6CEB6", "line": {"color": PALETTE["soft_border"], "width": 0.4}},
            customdata=custom,
            hovertemplate=(
                "<b>Matchday %{x}</b><br>"
                "Goals / Match: %{y:.2f}<br>"
                "Total Goals: %{customdata[0]} in %{customdata[1]} matches<br>"
                "Home: %{customdata[2]} &nbsp;|&nbsp; Away: %{customdata[3]}"
                "<extra></extra>"
            ),
        )
    )

    fig.add_trace(
        go.Scatter(
            x=trend_df["matchday"],
            y=trend_df["rolling_3_gpm"],
            name="3-MD Rolling Avg",
            mode="lines",
            line={"color": PALETTE["primary_green"], "width": 2.4},
            hovertemplate="Matchday %{x} — 3-MD Avg: %{y:.2f}<extra></extra>",
        )
    )

    if season_avg_gpm is not None:
        fig.add_hline(
            y=season_avg_gpm,
            line_dash="dash",
            line_color=PALETTE["dark_text"],
            line_width=1.1,
            annotation_text=f"Season avg {season_avg_gpm:.2f}",
            annotation_position="top right",
            annotation_font={"size": 10, "color": PALETTE["muted_text"]},
        )

    apply_brand_layout(fig)
    fig.update_layout(
        height=405,
        margin={"l": 48, "r": 20, "t": 34, "b": 46},
        bargap=0.28,
        xaxis={
            "title": "Matchday",
            "dtick": 5,
            "gridcolor": "rgba(0,0,0,0)",
            "linecolor": PALETTE["soft_border"],
        },
        yaxis={
            "title": "Goals per Match",
            "gridcolor": PALETTE["border"],
            "linecolor": PALETTE["soft_border"],
            "rangemode": "tozero",
        },
    )
    return fig


def render_chart_placeholder(
    title: str,
    chart_type: str,
    description: str,
    height_px: int = 230,
) -> None:
    """Render a clean bordered frame representing a planned Plotly visualization."""
    html = (
        '<div class="fppa-chart-frame">'
        '<div class="fppa-chart-frame-head">'
        f'<span class="fppa-chart-frame-title">{escape(title)}</span>'
        f'<span class="fppa-chart-frame-type">{escape(chart_type)}</span>'
        "</div>"
        f'<div class="fppa-chart-canvas" style="min-height: {int(height_px)}px;">'
        '<div class="fppa-chart-canvas-title">Visualization awaiting data</div>'
        f'<div class="fppa-chart-canvas-desc">{escape(description)}</div>'
        "</div>"
        "</div>"
    )
    st.markdown(html, unsafe_allow_html=True)
