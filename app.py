"""Entry point for PitchStats — Football Performance & Team Analytics."""

from __future__ import annotations

from collections.abc import Callable

import streamlit as st

from components.brand_header import render_brand_header
from components.layout import render_footer, render_notice_banner
from components.mobile_nav import render_mobile_nav
from components.sidebar import render_sidebar
from components.styles import inject_global_styles
from components.topbar import render_topbar
from config.navigation import DEFAULT_PAGE_KEY
from config.settings import APP_NAME, APP_SUBTITLE, BRAND_FAVICON_PATH
from services.data_bundle import ensure_data_bundle_ready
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
    page_icon = str(BRAND_FAVICON_PATH) if BRAND_FAVICON_PATH.exists() else None
    st.set_page_config(
        page_title=f"{APP_NAME} — {APP_SUBTITLE}",
        page_icon=page_icon,
        layout="wide",
        initial_sidebar_state="expanded",
    )

    inject_global_styles()
    bundle_status = ensure_data_bundle_ready()
    status = get_data_source_status()
    active_page = render_sidebar(status)

    render_brand_header()
    render_mobile_nav(active_page)
    render_topbar(active_page, status)
    if bundle_status.status == "failed":
        render_notice_banner(
            "Dataset Notice",
            bundle_status.message
            or "The configured private data bundle could not be loaded.",
        )
    renderer = PAGE_ROUTES.get(active_page, PAGE_ROUTES[DEFAULT_PAGE_KEY])
    renderer(status)
    render_footer()


if __name__ == "__main__":
    main()
