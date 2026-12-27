"""Podium highlight cards and contextual Plotly charts for Performance Rankings."""

from __future__ import annotations

from html import escape

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from components.charts import apply_brand_layout
from components.media import player_photo_img_html, team_logo_img_html
from config.theme import PALETTE


def _format_val(value: object, fmt: str) -> str:
    if value is None or pd.isna(value):
        return "N/A"
    if fmt == "float":
        return f"{float(value):.2f}" if abs(float(value)) < 10 else f"{float(value):.1f}"
    return f"{int(round(float(value))):,}"


def render_top_three_podium(
    ranked_df: pd.DataFrame,
    metric_col: str,
    metric_label: str,
    value_fmt: str = "int",
) -> None:
    """Render a clean 3-column podium highlighting the top three ranked players."""
    top3 = ranked_df.sort_values("board_rank", ascending=True).head(3)
    if top3.empty:
        return

    cols = st.columns(len(top3), gap="medium")
    for idx, (col, (_, r)) in enumerate(zip(cols, top3.iterrows()), start=1):
        name = str(r.get("player_name", "—"))
        pid = int(r["player_id"]) if pd.notna(r.get("player_id")) else None
        team = str(r.get("team", "—")) if pd.notna(r.get("team")) else "—"
        tid = int(r["team_id"]) if pd.notna(r.get("team_id")) else None
        pos = str(r.get("position", "N/A")) if pd.notna(r.get("position")) else "N/A"
        apps = f"{int(r['appearances'])} apps" if pd.notna(r.get("appearances")) else "N/A apps"
        stat_txt = _format_val(r.get(metric_col), value_fmt)

        bg = "#F3F8F2" if idx == 1 else "#FFFFFF"
        top_color = "#176B3A" if idx == 1 else ("#2E8B57" if idx == 2 else "#7BB894")
        rank_label = f"#{idx}"

        portrait = player_photo_img_html(pid, name, size=50)
        crest = team_logo_img_html(tid, team, size=14)

        html = (
            f'<div style="background:{bg};border:1px solid #E5EAE5;border-top:3px solid {top_color};'
            'border-radius:4px;padding:1.05rem 1.2rem;height:100%;display:flex;align-items:center;'
            'justify-content:space-between;gap:0.9rem;">'
            '<div style="display:flex;align-items:center;gap:0.8rem;min-width:0;">'
            f"{portrait}"
            '<div style="min-width:0;">'
            f'<div style="font-size:0.68rem;font-weight:700;letter-spacing:0.08em;color:#176B3A;text-transform:uppercase;">Rank {rank_label} · {escape(pos)}</div>'
            f'<div style="font-size:0.98rem;font-weight:700;color:#202820;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">{escape(name)}</div>'
            f'<div style="display:inline-flex;align-items:center;gap:0.32rem;font-size:0.75rem;color:#4D5A4D;margin-top:0.15rem;">{crest}<span>{escape(team)} · {escape(apps)}</span></div>'
            "</div>"
            "</div>"
            '<div style="text-align:right;flex-shrink:0;">'
            f'<div style="font-size:1.55rem;font-weight:700;color:#176B3A;line-height:1.1;font-variant-numeric:tabular-nums;">{escape(stat_txt)}</div>'
            f'<div style="font-size:0.66rem;font-weight:600;text-transform:uppercase;letter-spacing:0.06em;color:#697669;margin-top:0.18rem;">{escape(metric_label)}</div>'
            "</div>"
            "</div>"
        )
        with col:
            st.markdown(html, unsafe_allow_html=True)


def build_goals_assists_stacked_bar(df: pd.DataFrame, limit: int = 12) -> go.Figure | None:
    """Plot horizontal stacked Goals + Assists for top direct contributors."""
    clean = df.dropna(subset=["player_name", "goals", "assists"]).head(limit).iloc[::-1].reset_index(drop=True)
    if clean.empty:
        return None

    labels = [
        f"{r['player_name']} ({r['team']})" if pd.notna(r.get("team")) else str(r["player_name"])
        for _, r in clean.iterrows()
    ]
    totals = (clean["goals"].astype(int) + clean["assists"].astype(int)).tolist()

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            y=labels,
            x=clean["goals"].astype(int),
            name="Goals",
            orientation="h",
            marker={"color": PALETTE["primary_green"]},
            hovertemplate="<b>%{y}</b><br>Goals: %{x}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            y=labels,
            x=clean["assists"].astype(int),
            name="Assists",
            orientation="h",
            marker={"color": "#A6CEB6"},
            text=[str(t) for t in totals],
            textposition="outside",
            textfont={"size": 10.5, "color": PALETTE["dark_text"]},
            hovertemplate="<b>%{y}</b><br>Assists: %{x}<extra></extra>",
        )
    )

    max_x = max(totals, default=1) * 1.18
    apply_brand_layout(fig)
    fig.update_layout(
        barmode="stack",
        bargap=0.28,
        height=max(320, 120 + len(clean) * 24),
        margin={"l": 16, "r": 30, "t": 34, "b": 42},
        xaxis={"title": "Goals + Assists", "range": [0, max_x]},
        yaxis={
            "automargin": True,
            "gridcolor": "rgba(0,0,0,0)",
            "tickfont": {"size": 10.2, "color": PALETTE["dark_text"]},
        },
    )
    return fig


def build_attacking_profile_scatter(attacking_df: pd.DataFrame) -> go.Figure | None:
    """Plot Shots on Target vs. Goals sized by Attacking Index."""
    clean = attacking_df.dropna(subset=["player_name", "shots_on_target", "goals", "attacking_index"]).copy()
    if clean.empty:
        return None

    idx_vals = clean["attacking_index"].astype(float)
    sizes = 9 + ((idx_vals - idx_vals.min()) / max(1.0, idx_vals.max() - idx_vals.min())) * 14
    custom = clean[["team", "assists", "ga_per_90", "attacking_index"]].values

    fig = go.Figure(
        go.Scatter(
            x=clean["shots_on_target"].astype(float),
            y=clean["goals"].astype(float),
            mode="markers+text",
            text=clean["player_name"].astype(str),
            textposition="top center",
            textfont={"size": 9.5, "color": PALETTE["muted_text"]},
            marker={
                "size": sizes,
                "color": PALETTE["primary_green"],
                "line": {"color": PALETTE["white"], "width": 1.2},
                "opacity": 0.9,
            },
            customdata=custom,
            hovertemplate=(
                "<b>%{text}</b> (%{customdata[0]})<br>"
                "Shots on Target: %{x:.0f} &nbsp;|&nbsp; Goals: %{y:.0f}<br>"
                "Assists: %{customdata[1]:.0f} &nbsp;|&nbsp; G+A/90: %{customdata[2]:.2f}<br>"
                "Attacking Index: <b>%{customdata[3]:.1f}</b>"
                "<extra></extra>"
            ),
            showlegend=False,
        )
    )
    apply_brand_layout(fig)
    fig.update_layout(
        height=390,
        margin={"l": 48, "r": 22, "t": 18, "b": 46},
        xaxis={"title": "Shots on Target", "rangemode": "tozero"},
        yaxis={"title": "Goals Scored", "rangemode": "tozero"},
    )
    return fig


def build_defensive_actions_stacked_bar(defense_df: pd.DataFrame, limit: int = 12) -> go.Figure | None:
    """Plot stacked Tackles, Interceptions, and Blocks where recorded in players.csv."""
    clean = defense_df.dropna(subset=["player_name", "tackles"]).head(limit).iloc[::-1].reset_index(drop=True)
    if clean.empty:
        return None

    labels = [
        f"{r['player_name']} ({r['team']})" if pd.notna(r.get("team")) else str(r["player_name"])
        for _, r in clean.iterrows()
    ]
    fig = go.Figure()
    for name, col, color in (
        ("Tackles", "tackles", PALETTE["primary_green"]),
        ("Interceptions", "interceptions", "#4B9E6D"),
        ("Blocks", "blocks", "#A6CEB6"),
    ):
        vals = pd.to_numeric(clean[col], errors="coerce")
        if vals.notna().any():
            fig.add_trace(
                go.Bar(
                    y=labels,
                    x=vals,
                    name=name,
                    orientation="h",
                    marker={"color": color},
                    hovertemplate=f"<b>%{{y}}</b><br>{name}: %{{x}}<extra></extra>",
                )
            )

    apply_brand_layout(fig)
    fig.update_layout(
        barmode="stack",
        bargap=0.28,
        height=max(320, 120 + len(clean) * 24),
        margin={"l": 16, "r": 24, "t": 34, "b": 42},
        xaxis={"title": "Defensive Actions (missing segments omitted)"},
        yaxis={
            "automargin": True,
            "gridcolor": "rgba(0,0,0,0)",
            "tickfont": {"size": 10.2, "color": PALETTE["dark_text"]},
        },
    )
    return fig
