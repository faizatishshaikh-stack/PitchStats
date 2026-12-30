"""Interactive white-and-green Plotly chart builders for Player Analytics."""

from __future__ import annotations

from typing import Any

import pandas as pd
import plotly.graph_objects as go

from components.charts import apply_brand_layout
from config.theme import PALETTE


def build_player_ranking_bar(
    ranked_df: pd.DataFrame,
    metric_col: str,
    metric_label: str,
) -> go.Figure:
    """Plot horizontal bar leaderboard for any numeric player metric."""
    df = ranked_df.dropna(subset=["player_name", metric_col]).iloc[::-1].reset_index(drop=True)
    vals = pd.to_numeric(df[metric_col], errors="coerce")
    is_float = metric_col in ("goals_per_appearance", "goals_per_90", "assists_per_90", "rating")
    fmt = ".2f" if is_float else ".0f"

    colors = [
        PALETTE["primary_green"] if idx >= len(df) - 3 else "#7BB894"
        for idx in range(len(df))
    ]
    labels = [
        f"{r['player_name']} ({r['team']})" if pd.notna(r.get("team")) else str(r["player_name"])
        for _, r in df.iterrows()
    ]
    custom = pd.DataFrame(
        {
            "pos": df["position"].fillna("N/A").astype(str),
            "apps": df["appearances"].astype("Int64").astype(str).replace("<NA>", "N/A"),
            "mins": df["minutes"].astype("Int64").astype(str).replace("<NA>", "N/A"),
        }
    ).values

    fig = go.Figure(
        go.Bar(
            x=vals,
            y=labels,
            orientation="h",
            marker={"color": colors, "line": {"width": 0}},
            text=[f"{v:{fmt}}" for v in vals],
            textposition="outside",
            textfont={"size": 10.5, "color": PALETTE["dark_text"]},
            customdata=custom,
            hovertemplate=(
                f"<b>%{{y}}</b><br>"
                f"{metric_label}: %{{x:{fmt}}}<br>"
                "Position: %{customdata[0]} &nbsp;|&nbsp; Apps: %{customdata[1]} &nbsp;|&nbsp; Min: %{customdata[2]}"
                "<extra></extra>"
            ),
            showlegend=False,
        )
    )

    max_x = float(vals.max()) * 1.18 if not vals.empty and vals.max() > 0 else 1.0
    chart_h = max(300, min(500, 120 + len(df) * 24))
    apply_brand_layout(fig)
    fig.update_layout(
        height=chart_h,
        margin={"l": 16, "r": 32, "t": 18, "b": 42},
        xaxis={"title": metric_label, "range": [0, max_x]},
        yaxis={
            "automargin": True,
            "gridcolor": "rgba(0,0,0,0)",
            "tickfont": {"size": 10.2, "color": PALETTE["dark_text"]},
        },
    )
    return fig


def build_minutes_vs_output_scatter(
    df: pd.DataFrame,
    output_col: str = "goal_contributions",
    output_label: str = "Goal Contributions (G+A)",
    selected_player_id: int | None = None,
) -> go.Figure:
    """Plot Minutes Played vs. attacking output highlighting the selected player."""
    clean = df.dropna(subset=["minutes", output_col, "player_name"]).copy()
    clean["minutes_f"] = pd.to_numeric(clean["minutes"], errors="coerce")
    clean["out_f"] = pd.to_numeric(clean[output_col], errors="coerce")
    clean = clean.dropna(subset=["minutes_f", "out_f"])

    fig = go.Figure()
    is_sel = (
        clean["player_id"] == selected_player_id
        if (selected_player_id is not None and "player_id" in clean.columns)
        else pd.Series(False, index=clean.index)
    )

    others = clean.loc[~is_sel]
    if not others.empty:
        custom_o = others[["team", "position", "appearances"]].fillna("N/A").astype(str).values
        fig.add_trace(
            go.Scatter(
                x=others["minutes_f"],
                y=others["out_f"],
                mode="markers",
                name="Other Players",
                text=others["player_name"].astype(str),
                marker={
                    "size": 9,
                    "color": "#7BB894",
                    "line": {"color": PALETTE["white"], "width": 1},
                    "opacity": 0.85,
                },
                customdata=custom_o,
                hovertemplate=(
                    "<b>%{text}</b> (%{customdata[0]})<br>"
                    "Position: %{customdata[1]} &nbsp;|&nbsp; Apps: %{customdata[2]}<br>"
                    f"Minutes: %{{x:.0f}} &nbsp;|&nbsp; {output_label}: %{{y:.0f}}"
                    "<extra></extra>"
                ),
            )
        )

    sel = clean.loc[is_sel]
    if not sel.empty:
        custom_s = sel[["team", "position", "appearances"]].fillna("N/A").astype(str).values
        fig.add_trace(
            go.Scatter(
                x=sel["minutes_f"],
                y=sel["out_f"],
                mode="markers+text",
                name="Selected Player",
                text=sel["player_name"].astype(str),
                textposition="top center",
                textfont={"size": 10.5, "color": PALETTE["primary_green"]},
                marker={
                    "size": 13,
                    "color": PALETTE["primary_green"],
                    "line": {"color": PALETTE["white"], "width": 1.5},
                },
                customdata=custom_s,
                hovertemplate=(
                    "<b>%{text}</b> (%{customdata[0]})<br>"
                    "Position: %{customdata[1]} &nbsp;|&nbsp; Apps: %{customdata[2]}<br>"
                    f"Minutes: %{{x:.0f}} &nbsp;|&nbsp; {output_label}: %{{y:.0f}}"
                    "<extra></extra>"
                ),
            )
        )

    apply_brand_layout(fig)
    fig.update_layout(
        height=340,
        margin={"l": 48, "r": 22, "t": 34, "b": 46},
        xaxis={"title": "Minutes Played", "rangemode": "tozero"},
        yaxis={"title": output_label, "rangemode": "tozero"},
    )
    return fig


def build_position_distribution_bar(players_df: pd.DataFrame) -> go.Figure:
    """Plot player counts by position inside the retrieved ``players.csv`` sample."""
    counts = players_df["position"].fillna("Unknown").value_counts().sort_values(ascending=True)
    fig = go.Figure(
        go.Bar(
            x=counts.values.astype(int),
            y=counts.index.astype(str),
            orientation="h",
            marker={"color": PALETTE["secondary_green"]},
            text=counts.values.astype(int).astype(str),
            textposition="outside",
            textfont={"size": 11, "color": PALETTE["dark_text"]},
            hovertemplate="<b>%{y}</b><br>Players Retrieved: %{x}<extra></extra>",
            showlegend=False,
        )
    )
    max_x = int(counts.max()) + 4 if not counts.empty else 5
    apply_brand_layout(fig)
    fig.update_layout(
        height=290,
        bargap=0.35,
        margin={"l": 12, "r": 24, "t": 18, "b": 42},
        xaxis={"title": "Players in Snapshot", "range": [0, max_x]},
        yaxis={"automargin": True, "gridcolor": "rgba(0,0,0,0)"},
    )
    return fig


def build_selected_player_actions_bar(player_row: dict[str, Any]) -> go.Figure | None:
    """Plot available non-null action counts for the selected player."""
    metric_specs = [
        ("Goals", "goals", PALETTE["primary_green"]),
        ("Assists", "assists", PALETTE["primary_green"]),
        ("Shots", "shots", "#4B9E6D"),
        ("Shots on Target", "shots_on_target", "#4B9E6D"),
        ("Key Passes", "key_passes", "#7BB894"),
        ("Tackles", "tackles", "#A6CEB6"),
        ("Interceptions", "interceptions", "#A6CEB6"),
        ("Blocks", "blocks", "#A6CEB6"),
    ]
    labels, values, colors = [], [], []
    for label, col, color in metric_specs:
        raw = player_row.get(col)
        if raw is not None and pd.notna(raw):
            labels.append(label)
            values.append(int(raw))
            colors.append(color)

    if not labels:
        return None

    fig = go.Figure(
        go.Bar(
            x=values[::-1],
            y=labels[::-1],
            orientation="h",
            marker={"color": colors[::-1]},
            text=[str(v) for v in values[::-1]],
            textposition="outside",
            textfont={"size": 10.5, "color": PALETTE["dark_text"]},
            hovertemplate="<b>%{y}</b>: %{x}<extra></extra>",
            showlegend=False,
        )
    )
    max_x = max(values, default=1) * 1.24 if max(values, default=0) > 0 else 2
    apply_brand_layout(fig)
    fig.update_layout(
        height=320,
        bargap=0.32,
        margin={"l": 12, "r": 24, "t": 18, "b": 42},
        xaxis={"title": "Recorded Count", "range": [0, max_x]},
        yaxis={"automargin": True, "gridcolor": "rgba(0,0,0,0)"},
    )
    return fig
