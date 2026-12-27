"""Interactive white-and-green Plotly chart builders for Player Comparison."""

from __future__ import annotations

from html import escape
from typing import Any

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from components.charts import apply_brand_layout
from config.theme import PALETTE
from data_processing.player_comparison import format_metric_value


def build_goals_assists_comparison_bar(
    player_a: dict[str, Any],
    player_b: dict[str, Any],
) -> go.Figure | None:
    """Compare Goals, Assists, and G+A strictly where BOTH players have values."""
    name_a = str(player_a["player_name"])
    name_b = str(player_b["player_name"])
    esc_a, esc_b = escape(name_a), escape(name_b)
    specs = [("Goals", "goals"), ("Assists", "assists"), ("G+A", "goal_contributions")]

    labels, vals_a, vals_b = [], [], []
    for label, col in specs:
        va, vb = player_a.get(col), player_b.get(col)
        if va is not None and vb is not None and pd.notna(va) and pd.notna(vb):
            labels.append(label)
            vals_a.append(int(va))
            vals_b.append(int(vb))

    if not labels:
        return None

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=labels,
            y=vals_a,
            name=name_a,
            marker={"color": PALETTE["primary_green"]},
            text=[str(v) for v in vals_a],
            textposition="outside",
            textfont={"size": 11, "color": PALETTE["dark_text"]},
            hovertemplate=f"<b>{esc_a}</b><br>%{{x}}: %{{y}}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            x=labels,
            y=vals_b,
            name=name_b,
            marker={"color": "#A6CEB6"},
            text=[str(v) for v in vals_b],
            textposition="outside",
            textfont={"size": 11, "color": PALETTE["muted_text"]},
            hovertemplate=f"<b>{esc_b}</b><br>%{{x}}: %{{y}}<extra></extra>",
        )
    )

    max_y = max(max(vals_a), max(vals_b), 1) * 1.24
    apply_brand_layout(fig)
    fig.update_layout(
        barmode="group",
        bargap=0.34,
        bargroupgap=0.1,
        height=320,
        margin={"l": 44, "r": 16, "t": 34, "b": 40},
        xaxis={"gridcolor": "rgba(0,0,0,0)"},
        yaxis={"title": "Count", "range": [0, max_y]},
    )
    return fig


def build_minutes_appearances_chart(
    player_a: dict[str, Any],
    player_b: dict[str, Any],
) -> go.Figure | None:
    """Compare Appearances and Minutes Played on separate clean subplot scales."""
    name_a = str(player_a["player_name"])
    name_b = str(player_b["player_name"])
    a_app, b_app = player_a.get("appearances"), player_b.get("appearances")
    a_min, b_min = player_a.get("minutes"), player_b.get("minutes")

    has_app = a_app is not None and b_app is not None and pd.notna(a_app) and pd.notna(b_app)
    has_min = a_min is not None and b_min is not None and pd.notna(a_min) and pd.notna(b_min)
    if not has_app and not has_min:
        return None

    fig = make_subplots(rows=1, cols=2, subplot_titles=("Appearances", "Minutes Played"), horizontal_spacing=0.16)

    if has_app:
        vals = [int(a_app), int(b_app)]
        fig.add_trace(
            go.Bar(
                x=[name_a, name_b],
                y=vals,
                marker={"color": [PALETTE["primary_green"], "#A6CEB6"]},
                text=[str(v) for v in vals],
                textposition="outside",
                textfont={"size": 11, "color": PALETTE["dark_text"]},
                hovertemplate="<b>%{x}</b><br>Appearances: %{y}<extra></extra>",
                showlegend=False,
            ),
            row=1,
            col=1,
        )
        fig.update_yaxes(range=[0, max(vals, default=1) * 1.25 + 1], gridcolor=PALETTE["border"], row=1, col=1)

    if has_min:
        vals = [int(a_min), int(b_min)]
        fig.add_trace(
            go.Bar(
                x=[name_a, name_b],
                y=vals,
                marker={"color": [PALETTE["primary_green"], "#A6CEB6"]},
                text=[f"{v:,}" for v in vals],
                textposition="outside",
                textfont={"size": 11, "color": PALETTE["dark_text"]},
                hovertemplate="<b>%{x}</b><br>Minutes: %{y:,}<extra></extra>",
                showlegend=False,
            ),
            row=1,
            col=2,
        )
        fig.update_yaxes(range=[0, max(vals, default=1) * 1.25 + 10], gridcolor=PALETTE["border"], row=1, col=2)

    apply_brand_layout(fig)
    fig.update_layout(
        height=320,
        margin={"l": 44, "r": 16, "t": 44, "b": 46},
        bargap=0.4,
    )
    fig.update_xaxes(gridcolor="rgba(0,0,0,0)", linecolor=PALETTE["soft_border"])
    fig.update_annotations(font={"size": 11.5, "color": PALETTE["muted_text"]})
    return fig


def build_player_radar_chart(
    radar_rows: list[dict[str, Any]],
    name_a: str,
    name_b: str,
) -> go.Figure | None:
    """Plot white-and-green radar chart scaled 0–100 to cached pool maxima."""
    if len(radar_rows) < 3:
        return None

    categories = [r["label"] for r in radar_rows] + [radar_rows[0]["label"]]
    scaled_a = [r["scaled_a"] for r in radar_rows] + [radar_rows[0]["scaled_a"]]
    scaled_b = [r["scaled_b"] for r in radar_rows] + [radar_rows[0]["scaled_b"]]
    raw_a_txt = [format_metric_value(r["raw_a"], r["fmt"]) for r in radar_rows] + [
        format_metric_value(radar_rows[0]["raw_a"], radar_rows[0]["fmt"])
    ]
    raw_b_txt = [format_metric_value(r["raw_b"], r["fmt"]) for r in radar_rows] + [
        format_metric_value(radar_rows[0]["raw_b"], radar_rows[0]["fmt"])
    ]

    esc_a, esc_b = escape(name_a), escape(name_b)
    fig = go.Figure()
    fig.add_trace(
        go.Scatterpolar(
            r=scaled_a,
            theta=categories,
            fill="toself",
            fillcolor="rgba(23, 107, 58, 0.22)",
            line={"color": PALETTE["primary_green"], "width": 2.2},
            name=name_a,
            customdata=raw_a_txt,
            hovertemplate=f"<b>{esc_a}</b><br>%{{theta}}: %{{customdata}} (index %{{r:.0f}}/100)<extra></extra>",
        )
    )
    fig.add_trace(
        go.Scatterpolar(
            r=scaled_b,
            theta=categories,
            fill="toself",
            fillcolor="rgba(123, 184, 148, 0.24)",
            line={"color": PALETTE["dark_text"], "width": 1.8, "dash": "dash"},
            name=name_b,
            customdata=raw_b_txt,
            hovertemplate=f"<b>{esc_b}</b><br>%{{theta}}: %{{customdata}} (index %{{r:.0f}}/100)<extra></extra>",
        )
    )

    apply_brand_layout(fig)
    fig.update_layout(
        height=370,
        margin={"l": 56, "r": 56, "t": 44, "b": 36},
        polar={
            "bgcolor": PALETTE["white"],
            "radialaxis": {
                "visible": True,
                "range": [0, 105],
                "tickvals": [25, 50, 75, 100],
                "tickfont": {"size": 9, "color": PALETTE["subtle_text"]},
                "gridcolor": PALETTE["border"],
                "linecolor": PALETTE["border"],
            },
            "angularaxis": {
                "tickfont": {"size": 10.5, "color": PALETTE["dark_text"]},
                "gridcolor": PALETTE["border"],
                "linecolor": PALETTE["soft_border"],
            },
        },
    )
    return fig


def build_diverging_share_chart(
    comparable_metrics: list[dict[str, Any]],
    name_a: str,
    name_b: str,
) -> go.Figure | None:
    """Plot 100% stacked head-to-head share bars with exact raw values labeled."""
    rows = [m for m in comparable_metrics if (m["val_a"] + m["val_b"]) > 0]
    if not rows:
        return None

    rows = list(reversed(rows))
    labels = [m["label"] for m in rows]
    share_a, share_b, txt_a, txt_b = [], [], [], []
    for m in rows:
        total = m["val_a"] + m["val_b"]
        share_a.append(round((m["val_a"] / total) * 100.0, 1))
        share_b.append(round((m["val_b"] / total) * 100.0, 1))
        txt_a.append(format_metric_value(m["val_a"], m["fmt"]))
        txt_b.append(format_metric_value(m["val_b"], m["fmt"]))

    esc_a, esc_b = escape(name_a), escape(name_b)
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            y=labels,
            x=share_a,
            orientation="h",
            name=name_a,
            marker={"color": PALETTE["primary_green"]},
            text=txt_a,
            textposition="inside",
            insidetextanchor="middle",
            textfont={"size": 10.5, "color": PALETTE["white"]},
            customdata=txt_a,
            hovertemplate=f"<b>{esc_a}</b><br>%{{y}}: %{{customdata}} (%{{x:.1f}}% share)<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            y=labels,
            x=share_b,
            orientation="h",
            name=name_b,
            marker={"color": "#A6CEB6"},
            text=txt_b,
            textposition="inside",
            insidetextanchor="middle",
            textfont={"size": 10.5, "color": PALETTE["dark_text"]},
            customdata=txt_b,
            hovertemplate=f"<b>{esc_b}</b><br>%{{y}}: %{{customdata}} (%{{x:.1f}}% share)<extra></extra>",
        )
    )

    chart_h = max(320, 100 + len(rows) * 32)
    apply_brand_layout(fig)
    fig.update_layout(
        barmode="stack",
        bargap=0.3,
        height=chart_h,
        margin={"l": 16, "r": 18, "t": 38, "b": 38},
        xaxis={
            "title": "Head-to-Head Share (%) — Raw values shown inside bars",
            "range": [0, 100],
            "tickvals": [0, 25, 50, 75, 100],
        },
        yaxis={
            "automargin": True,
            "gridcolor": "rgba(0,0,0,0)",
            "tickfont": {"size": 10.5, "color": PALETTE["dark_text"]},
        },
    )
    return fig
