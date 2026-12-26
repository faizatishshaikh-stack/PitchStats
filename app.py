"""Entry point for Football Player Performance & Team Analytics."""

from __future__ import annotations

from collections.abc import Callable

import streamlit as st

from components.layout import render_footer
from components.sidebar import render_sidebar
from components.styles import inject_global_styles
from config.navigation import DEFAULT_PAGE_KEY
from config.settings import APP_NAME
from services.data_service import DataSourceStatus, get_data_source_status
from views import (
    about,
    data_insights,
    league_insights,
    match_analysis,
    overview,
    performance_rankings,
    player_analytics,
    player_comparison,
    team_analytics,
)

PageRenderer = Callable[[DataSourceStatus], None]

PAGE_ROUTES: dict[str, PageRenderer] = {
    "overview": overview.render,
    "player_analytics": player_analytics.render,
    "team_analytics": team_analytics.render,
    "player_comparison": player_comparison.render,
    "league_insights": league_insights.render,
    "performance_rankings": performance_rankings.render,
    "match_analysis": match_analysis.render,
    "data_insights": data_insights.render,
    "about": about.render,
}


def main() -> None:
    """Configure page metadata, render navigation, and dispatch the active view."""
    st.set_page_config(
        page_title=APP_NAME,
        layout="wide",
        initial_sidebar_state="expanded",
    )

    inject_global_styles()
    status = get_data_source_status()
    active_page = render_sidebar(status)

    renderer = PAGE_ROUTES.get(active_page, PAGE_ROUTES[DEFAULT_PAGE_KEY])
    renderer(status)
    render_footer()


if __name__ == "__main__":
    main()
