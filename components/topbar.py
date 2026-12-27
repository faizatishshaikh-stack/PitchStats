"""Reusable compact top navigation bar displayed consistently across all pages."""

from __future__ import annotations

from html import escape

import streamlit as st

from config.navigation import DEFAULT_PAGE_KEY, NAV_BY_KEY
from config.settings import PREMIER_LEAGUE_NAME
from data_processing.analytics import format_season_label
from data_processing.storage import load_metadata
from services.data_service import DataSourceStatus


def render_topbar(active_page: str, status: DataSourceStatus) -> None:
    """Render slim top bar with section breadcrumb, competition, and season as simple text."""
    nav_item = NAV_BY_KEY.get(active_page, NAV_BY_KEY[DEFAULT_PAGE_KEY])
    api_cfg = status.api_settings
    meta = load_metadata(
        league_id=api_cfg.default_league_id,
        season=api_cfg.default_season,
    )

    competition = (
        ((meta or {}).get("coverage") or {}).get("league_name")
        or PREMIER_LEAGUE_NAME
    )
    season_year = (meta or {}).get("season") or api_cfg.default_season
    season_label = format_season_label(season_year)

    html = (
        '<div class="pm-topbar">'
        '<div class="pm-topbar-crumb">'
        f'<span class="pm-topbar-group">{escape(nav_item.group)}</span>'
        '<span class="pm-topbar-sep">/</span>'
        f'<span class="pm-topbar-current">{escape(nav_item.label)}</span>'
        "</div>"
        '<div class="pm-topbar-meta">'
        f'<span class="pm-topbar-val">{escape(str(competition))}</span>'
        '<span class="pm-topbar-divider"></span>'
        f'<span class="pm-topbar-val">{escape(season_label)}</span>'
        "</div>"
        "</div>"
    )
    st.markdown(html, unsafe_allow_html=True)
