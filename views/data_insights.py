"""8. Data Insights view — live source readiness, API diagnostics, and schema overview."""

from __future__ import annotations

import streamlit as st

from components.cards import render_info_card, render_kpi_row
from components.empty_states import render_empty_state
from components.layout import (
    render_clean_table,
    render_page_header,
    render_section_heading,
    render_vertical_spacer,
)
from config.settings import PREMIER_LEAGUE_ID, PREMIER_LEAGUE_NAME
from data_processing.schemas import SCHEMA_REGISTRY
from services.api_football import test_api_connection
from services.cache_manager import clear_all_data_caches, get_cache_configuration
from services.data_service import DataSourceStatus


def _format_size(size_bytes: int) -> str:
    if size_bytes < 1024:
        return f"{size_bytes} B"
    if size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    return f"{size_bytes / (1024 * 1024):.2f} MB"


def render(status: DataSourceStatus) -> None:
    """Render Data Insights showing real API readiness, schemas, and cache controls."""
    cache_cfg = get_cache_configuration()
    api_cfg = status.api_settings
    league_label = (
        f"{PREMIER_LEAGUE_NAME} ({api_cfg.default_league_id})"
        if api_cfg.default_league_id == PREMIER_LEAGUE_ID
        else f"League ID {api_cfg.default_league_id}"
    )

    render_page_header(
        title="Data Insights",
        subtitle=(
            "API-Football connection readiness, Premier League defaults, local CSV/Excel discovery, "
            "canonical data schemas, and cache controls."
        ),
        section_group="Platform  /  Data & Diagnostics",
        status_label=status.summary_label,
        status_active=status.has_any_source,
    )

    render_kpi_row(
        [
            (
                "API-Football Status",
                "Ready" if status.api_configured else "Key Needed",
                f"Provider: {api_cfg.provider}",
            ),
            (
                "Default Competition",
                league_label,
                f"Default season: {api_cfg.default_season}",
            ),
            (
                "Local Files",
                str(len(status.local_files)),
                "Detected in data/raw/",
            ),
            (
                "API Cache TTL",
                f"{cache_cfg['api_ttl_seconds']}s",
                f"Dataset TTL: {cache_cfg['dataset_ttl_seconds']}s",
            ),
        ]
    )

    render_section_heading(
        "API-Football Configuration",
        meta="Secret values are never displayed; no automatic calls run on page load",
    )
    render_clean_table(
        headers=["Setting", "State", "Source"],
        rows=[
            ["FOOTBALL_API_PROVIDER", api_cfg.provider, "Streamlit secrets or .env"],
            ["FOOTBALL_API_BASE_URL", api_cfg.base_url or "Missing", "Resolved provider endpoint"],
            [
                "FOOTBALL_API_KEY",
                "Provided (masked)" if api_cfg.is_key_present else "Missing",
                "Streamlit secrets or .env",
            ],
            [
                "FOOTBALL_DEFAULT_LEAGUE_ID",
                str(api_cfg.default_league_id),
                "Premier League default (39)",
            ],
            [
                "FOOTBALL_DEFAULT_SEASON",
                str(api_cfg.default_season),
                "Configurable via env / secrets",
            ],
            [
                "API_TIMEOUT_SECONDS",
                f"{api_cfg.timeout_seconds} seconds",
                "Default or environment override",
            ],
        ],
    )

    render_vertical_spacer("sm")
    btn_col_1, btn_col_2, btn_spacer = st.columns(
        [1.2, 1.2, 2.6], gap="medium", vertical_alignment="center"
    )
    with btn_col_1:
        if st.button("Test API Connection", key="btn_test_api", use_container_width=True):
            with st.spinner("Checking /status endpoint..."):
                check = test_api_connection()
            if check.ok:
                quota_msg = ""
                if check.rate_limit and check.rate_limit.remaining is not None:
                    quota_msg = (
                        f" Remaining requests: {check.rate_limit.remaining}"
                        + (
                            f" / {check.rate_limit.limit}"
                            if check.rate_limit.limit is not None
                            else ""
                        )
                        + "."
                    )
                st.success(f"API-Football connection succeeded.{quota_msg}")
            else:
                st.warning(check.error or "API connection check failed.")
    with btn_col_2:
        if st.button("Clear Data Cache", key="btn_clear_cache", use_container_width=True):
            clear_all_data_caches()
            st.success("All cached entries cleared.")
    with btn_spacer:
        st.caption(
            "Testing calls API-Football's /status endpoint on demand only. "
            "Set FOOTBALL_API_KEY in .env or .streamlit/secrets.toml first."
        )

    render_section_heading(
        "Mapped API-Football Endpoints",
        meta="Implemented in services/api_football.py",
    )
    render_clean_table(
        headers=["Dataset", "Endpoint", "Fetch Function", "Target Schema"],
        rows=[
            ["Player Statistics", "/players", "fetch_players() / fetch_players_paginated()", "players"],
            ["Top Scorers", "/players/topscorers", "fetch_top_scorers()", "top_scorers"],
            ["Top Assists", "/players/topassists", "fetch_top_assists()", "top_assists"],
            ["Team Information", "/teams", "fetch_teams()", "team_profiles"],
            ["League Standings", "/standings", "fetch_standings()", "standings"],
            ["Fixtures", "/fixtures", "fetch_fixtures()", "fixtures"],
            ["Match Results", "/fixtures?status=FT-AET-PEN", "fetch_match_results()", "fixtures"],
        ],
    )

    render_section_heading(
        "Canonical Dataset Schemas",
        meta="Shared across API-Football and future CSV/Excel sources",
    )
    render_clean_table(
        headers=["Schema Key", "Field Count", "Primary Scope"],
        rows=[
            ["players", str(len(SCHEMA_REGISTRY["players"])), "Player statistics & per-90/CSV enrichment fields"],
            ["top_scorers", str(len(SCHEMA_REGISTRY["top_scorers"])), "Ranked goalscorers leaderboard"],
            ["top_assists", str(len(SCHEMA_REGISTRY["top_assists"])), "Ranked assist leaders leaderboard"],
            ["team_profiles", str(len(SCHEMA_REGISTRY["team_profiles"])), "Club metadata, codes, founded year & venues"],
            ["teams", str(len(SCHEMA_REGISTRY["teams"])), "Season team aggregates (CSV/Excel enrichment ready)"],
            ["standings", str(len(SCHEMA_REGISTRY["standings"])), "League table, form, home/away splits"],
            ["fixtures", str(len(SCHEMA_REGISTRY["fixtures"])), "Scheduled fixtures and completed match results"],
            ["matches", str(len(SCHEMA_REGISTRY["matches"])), "Historical match stats (xG/possession CSV ready)"],
        ],
    )

    render_section_heading(
        "Local CSV / Excel Datasets",
        meta="Scanned from data/raw/",
    )
    if status.local_files:
        render_clean_table(
            headers=["Filename", "Format", "Size"],
            rows=[
                [item.name, item.extension.upper().lstrip("."), _format_size(item.size_bytes)]
                for item in status.local_files
            ],
        )
    else:
        render_empty_state(
            eyebrow="No Files Detected",
            title="No CSV or Excel files found in data/raw/",
            message=(
                "Historical football CSV (.csv) or Excel (.xlsx / .xls) files placed in "
                "data/raw/ can later supplement API-Football with xG/xA and multi-season records. "
                "Every schema includes a source column to keep API and file data cleanly separated."
            ),
        )

    render_vertical_spacer("sm")
    render_info_card(
        title="Automated Analytical Insights (Planned)",
        body=(
            "Once API data is wired into the individual views, this section will host "
            "data completeness summaries, caching diagnostics, and Pandas/NumPy statistical notes."
        ),
        tinted=True,
    )
