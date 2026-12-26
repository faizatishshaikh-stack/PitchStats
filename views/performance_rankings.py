"""6. Performance Rankings view."""

from __future__ import annotations

import streamlit as st

from components.charts import render_chart_placeholder
from components.empty_states import render_disabled_filter_bar, render_empty_state
from components.layout import (
    render_clean_table,
    render_page_header,
    render_section_heading,
    render_vertical_spacer,
)
from services.data_service import DataSourceStatus


def render(status: DataSourceStatus) -> None:
    """Render the Performance Rankings leaderboard scaffold."""
    render_page_header(
        title="Performance Rankings",
        subtitle=(
            "Structured, sortable leaderboards for players and teams with configurable "
            "minimum-minutes, league, and positional filters."
        ),
        section_group="Competitions  /  Leaderboards",
        status_label=status.summary_label,
        status_active=status.has_any_source,
    )

    render_disabled_filter_bar(
        [
            ("Entity Type", "Players"),
            ("Ranking Metric", "Goals"),
            ("Position", "All positions"),
            ("Min. Minutes", "0 minutes"),
        ]
    )

    render_vertical_spacer("sm")

    render_empty_state(
        title="No leaderboard data available",
        message=(
            "Ranking tables require verified player or team records. Once connected, "
            "you will be able to rank contributors across attacking, creative, passing, "
            "and defensive metrics with transparent tie-breaking and volume filters."
        ),
    )

    render_section_heading(
        "Planned Leaderboard Categories",
        meta="Will render as sortable tables & horizontal bar charts",
    )
    render_clean_table(
        headers=["Category", "Example Metrics", "Default Basis"],
        rows=[
            ["Scoring Output", "Goals, xG, Shots on Target, Non-Penalty Goals", "Total / Per 90"],
            ["Chance Creation", "Assists, xA, Key Passes, Goal Contributions", "Total / Per 90"],
            ["Defensive Work", "Tackles, Interceptions, Clean Sheets", "Total / Per 90"],
            ["Team Efficiency", "Points per Match, Goal Difference, xG Differential", "Per Match"],
        ],
    )

    render_vertical_spacer("sm")
    render_chart_placeholder(
        title="Top Ranked Contributors",
        chart_type="Horizontal Bar",
        description="Displays the top-N filtered players or clubs ranked by the active metric once real data is connected.",
        height_px=210,
    )
