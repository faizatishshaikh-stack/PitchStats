"""Interactive white-and-green Plotly chart builders for Data Insights."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from components.charts import apply_brand_layout
from config.theme import PALETTE
from services.media_cache import get_team_logo_data_uri


def build_regression_scatter(
    df: pd.DataFrame,
    x_col: str,
    y_col: str,
    x_label: str,
    y_label: str,
    text_col: str,
    rel: dict[str, Any],
    use_logos: bool = False,
    invert_y: bool = False,
    height_px: int = 380,
) -> go.Figure:
    """Plot scatter points with real OLS linear trendline and ``r`` / ``R²`` label."""
    work = df.copy()
    work["_x"] = pd.to_numeric(work[x_col], errors="coerce")
    work["_y"] = pd.to_numeric(work[y_col], errors="coerce")
    work = work.dropna(subset=["_x", "_y", text_col])

    xv = work["_x"].astype(float)
    yv = work["_y"].astype(float)
    x_min, x_max = float(xv.min()), float(xv.max())
    y_min, y_max = float(yv.min()), float(yv.max())
    x_pad = max(1.0, (x_max - x_min) * 0.12)
    y_pad = max(1.0, (y_max - y_min) * 0.14)

    fig = go.Figure()

    # OLS Trendline
    if rel.get("slope") is not None and rel.get("intercept") is not None:
        xs = np.linspace(x_min, x_max, 25)
        ys = rel["slope"] * xs + rel["intercept"]
        fig.add_trace(
            go.Scatter(
                x=xs,
                y=ys,
                mode="lines",
                name="Linear trend",
                line={"color": PALETTE["primary_green"], "width": 1.8, "dash": "dash"},
                hoverinfo="skip",
                showlegend=False,
            )
        )

    images: list[dict[str, Any]] = []
    if use_logos and "team_id" in work.columns:
        logo_w = ((x_max + x_pad) - (x_min - x_pad)) * 0.088
        logo_h = ((y_max + y_pad) - (y_min - y_pad)) * 0.095
        for _, row in work.iterrows():
            tid = int(row["team_id"]) if pd.notna(row.get("team_id")) else None
            images.append(
                {
                    "source": get_team_logo_data_uri(tid, str(row[text_col])),
                    "xref": "x",
                    "yref": "y",
                    "x": float(row["_x"]),
                    "y": float(row["_y"]),
                    "sizex": logo_w,
                    "sizey": logo_h,
                    "xanchor": "center",
                    "yanchor": "middle",
                    "sizing": "contain",
                    "layer": "above",
                    "opacity": 0.95,
                }
            )
        marker_cfg = {"size": 22, "color": "rgba(23, 107, 58, 0.01)"}
    else:
        marker_cfg = {
            "size": 9,
            "color": PALETTE["secondary_green"],
            "line": {"color": PALETTE["white"], "width": 1},
            "opacity": 0.88,
        }

    fig.add_trace(
        go.Scatter(
            x=xv,
            y=yv,
            mode="markers",
            text=work[text_col].astype(str),
            marker=marker_cfg,
            hovertemplate=(
                "<b>%{text}</b><br>"
                f"{x_label}: %{{x:.1f}}<br>"
                f"{y_label}: %{{y:.1f}}<extra></extra>"
            ),
            showlegend=False,
        )
    )

    if rel.get("r") is not None:
        badge_txt = f"r = {rel['r']:.2f}  ·  R² = {rel['r2']:.2f}  (n = {rel['n']})"
        fig.add_annotation(
            x=0.02,
            y=0.98,
            xref="paper",
            yref="paper",
            xanchor="left",
            yanchor="top",
            text=badge_txt,
            showarrow=False,
            font={"size": 10.5, "color": PALETTE["primary_green"]},
            bgcolor=PALETTE["light_green"],
            bordercolor=PALETTE["border"],
            borderwidth=1,
            borderpad=4,
        )

    y_range = [y_max + y_pad, max(0.0, y_min - y_pad)] if invert_y else [y_min - y_pad, y_max + y_pad]
    apply_brand_layout(fig)
    fig.update_layout(
        height=height_px,
        margin={"l": 50, "r": 20, "t": 18, "b": 46},
        images=images,
        xaxis={"title": x_label, "range": [x_min - x_pad, x_max + x_pad]},
        yaxis={"title": y_label, "range": y_range},
    )
    return fig


def build_correlation_heatmap(corr_df: pd.DataFrame) -> go.Figure:
    """Render a strictly white-and-green Pearson correlation heatmap."""
    z_vals = corr_df.to_numpy(dtype=float)
    labels = list(corr_df.columns)
    text_vals = [[f"{v:.2f}" for v in row] for row in z_vals]

    # Strict monochrome green diverging scale: muted green-gray (-1) -> white (0) -> primary green (+1)
    colorscale = [
        [0.0, "#697669"],
        [0.25, "#D6E0D6"],
        [0.5, "#FFFFFF"],
        [0.75, "#7BB894"],
        [1.0, "#176B3A"],
    ]

    fig = go.Figure(
        go.Heatmap(
            z=z_vals,
            x=labels,
            y=labels,
            zmin=-1.0,
            zmax=1.0,
            colorscale=colorscale,
            text=text_vals,
            texttemplate="%{text}",
            textfont={"size": 10, "color": PALETTE["dark_text"]},
            hovertemplate="<b>%{y} vs %{x}</b><br>Pearson r: %{z:.2f}<extra></extra>",
            colorbar={
                "thickness": 12,
                "len": 0.88,
                "tickvals": [-1, -0.5, 0, 0.5, 1],
                "tickfont": {"size": 10, "color": PALETTE["muted_text"]},
                "outlinecolor": PALETTE["border"],
                "outlinewidth": 1,
            },
        )
    )
    apply_brand_layout(fig)
    fig.update_layout(
        height=400,
        margin={"l": 12, "r": 16, "t": 18, "b": 24},
        xaxis={"tickangle": -35, "automargin": True, "gridcolor": "rgba(0,0,0,0)"},
        yaxis={"autorange": "reversed", "automargin": True, "gridcolor": "rgba(0,0,0,0)"},
    )
    return fig


def build_scoreline_frequency_bar(scoreline_df: pd.DataFrame) -> go.Figure:
    """Plot horizontal bar chart of the most common exact Home–Away scorelines."""
    df = scoreline_df.iloc[::-1].reset_index(drop=True)
    fig = go.Figure(
        go.Bar(
            y=df["scoreline"].astype(str),
            x=df["matches"].astype(int),
            orientation="h",
            marker={"color": PALETTE["primary_green"]},
            text=[f"{int(m)} ({p:.1f}%)" for m, p in zip(df["matches"], df["pct"])],
            textposition="outside",
            textfont={"size": 10.5, "color": PALETTE["dark_text"]},
            hovertemplate="<b>Scoreline %{y}</b><br>Matches: %{x}<extra></extra>",
            showlegend=False,
        )
    )
    max_x = int(df["matches"].max()) * 1.28 if not df.empty else 10
    apply_brand_layout(fig)
    fig.update_layout(
        height=380,
        bargap=0.28,
        margin={"l": 68, "r": 34, "t": 18, "b": 44},
        xaxis={"title": "Number of Matches (Home–Away)", "range": [0, max_x]},
        yaxis={"gridcolor": "rgba(0,0,0,0)", "tickfont": {"size": 11, "color": PALETTE["dark_text"]}},
    )
    return fig


def build_halves_by_matchday_chart(halves_trend_df: pd.DataFrame) -> go.Figure:
    """Plot 1st-half vs. 2nd-half league goals across all 38 matchdays."""
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=halves_trend_df["matchday"].astype(int),
            y=halves_trend_df["first_half_goals"].astype(int),
            name="1st-Half Goals",
            mode="lines+markers",
            line={"color": "#7BB894", "width": 2},
            marker={"size": 5},
            hovertemplate="<b>Matchday %{x}</b><br>1st-Half Goals: %{y}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=halves_trend_df["matchday"].astype(int),
            y=halves_trend_df["second_half_goals"].astype(int),
            name="2nd-Half Goals",
            mode="lines+markers",
            line={"color": PALETTE["primary_green"], "width": 2.2},
            marker={"size": 5.5},
            hovertemplate="<b>Matchday %{x}</b><br>2nd-Half Goals: %{y}<extra></extra>",
        )
    )
    apply_brand_layout(fig)
    fig.update_layout(
        height=380,
        margin={"l": 46, "r": 18, "t": 34, "b": 44},
        xaxis={"title": "Matchday", "dtick": 5, "gridcolor": "rgba(0,0,0,0)"},
        yaxis={"title": "Goals Scored", "rangemode": "tozero"},
    )
    return fig
