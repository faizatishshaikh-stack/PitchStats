"""9. About Project view — architecture, technology stack, palette, and roadmap."""

from __future__ import annotations

import streamlit as st

from components.cards import render_info_card
from components.layout import (
    render_clean_table,
    render_page_header,
    render_section_heading,
    render_vertical_spacer,
)
from config.settings import APP_NAME, APP_TAGLINE, APP_VERSION
from config.theme import PALETTE
from services.data_service import DataSourceStatus


def _swatch_cell(hex_code: str, name: str) -> str:
    return (
        f'__RAW__<span class="fppa-swatch" style="background-color:{hex_code};"></span>'
        f"{name} &nbsp;<code>{hex_code}</code>"
    )


def render(status: DataSourceStatus) -> None:
    """Render project overview, modular architecture, design tokens, and roadmap."""
    render_page_header(
        title="About Project",
        subtitle=f"{APP_NAME} — {APP_TAGLINE}.",
        section_group="Platform  /  Documentation",
        status_label=f"v{APP_VERSION}",
        status_active=True,
    )

    left, right = st.columns(2, gap="medium")
    with left:
        render_info_card(
            title="Project Purpose",
            body=(
                "A structured, reproducible football analytics platform designed to turn "
                "raw match, player, and team datasets into clear, verifiable visual insights. "
                "Built with strict separation between frontend views, data processing pipelines, "
                "API communication, and reusable UI components."
            ),
        )
    with right:
        render_info_card(
            title="Data Integrity Policy",
            body=(
                "No fabricated player statistics, club records, or synthetic trendlines are "
                "shown anywhere in the platform. Sections display honest empty states until "
                "authentic CSV/Excel datasets or external football API feeds are connected."
            ),
            tinted=True,
        )

    render_section_heading("Technology Stack", meta="Minimal core dependencies")
    render_clean_table(
        headers=["Layer", "Technology", "Responsibility"],
        rows=[
            ["Frontend & App Runtime", "Python, Streamlit", "Interactive multipage layout, sidebar navigation, session state"],
            ["Data Analysis", "Pandas, NumPy", "Ingestion, cleaning, normalization, per-90 rates, aggregations"],
            ["Visualizations", "Plotly", "Interactive charts styled with the white-and-green palette"],
            ["API Communication", "Requests", "Session-managed HTTP client with timeouts and rate-limit handling"],
            ["Dataset Formats", "CSV, Excel (openpyxl)", "Local historical files and future interactive uploads"],
            ["Configuration & Secrets", "python-dotenv, st.secrets", "Secure API credential loading outside source control"],
        ],
    )

    render_section_heading("Modular Project Architecture", meta="Separation of concerns")
    render_clean_table(
        headers=["Directory / File", "Role"],
        rows=[
            ["__RAW__<code>app.py</code>", "Application entry point, page config, stylesheet injection, view routing"],
            ["__RAW__<code>config/</code>", "Design tokens, settings, secure secret lookup, ordered navigation registry"],
            ["__RAW__<code>components/</code>", "Reusable CSS, headers, KPI cards, empty states, sidebar, Plotly theme helper"],
            ["__RAW__<code>views/</code>", "Nine independent page modules corresponding to each navigation section"],
            ["__RAW__<code>services/</code>", "Requests-based API client, cache manager, unified data-source status facade"],
            ["__RAW__<code>data_processing/</code>", "Canonical schemas, CSV/Excel loaders, cleaning & preprocessing foundation"],
            ["__RAW__<code>data/raw/</code>", "Local staging directory for unversioned CSV and Excel datasets"],
        ],
    )

    render_section_heading("Visual Design System", meta="Strict white-and-green palette")
    render_clean_table(
        headers=["Token", "Colour & Hex", "Usage"],
        rows=[
            ["Background", _swatch_cell(PALETTE["white"], "White"), "Primary page canvas, cards, chart backgrounds"],
            ["Primary Accent", _swatch_cell(PALETTE["primary_green"], "Primary Green"), "Brand mark, active nav bar, KPI top rules, headings"],
            ["Surface Tint", _swatch_cell(PALETTE["light_green"], "Light Green"), "Empty states, active nav row, table headers, status box"],
            ["Secondary Accent", _swatch_cell(PALETTE["secondary_green"], "Secondary Green"), "Chart series accents, focus outlines, subtle labels"],
            ["Typography", _swatch_cell(PALETTE["dark_text"], "Dark Text"), "Primary body text, titles, numeric metrics"],
            ["Hairline Borders", _swatch_cell(PALETTE["border"], "Borders"), "Card frames, section dividers, table gridlines"],
        ],
    )

    render_section_heading("Development Roadmap", meta="Phased delivery")
    render_clean_table(
        headers=["Phase", "Focus", "Status"],
        rows=[
            ["Phase 1", "Project setup, modular architecture, navigation, white-and-green frontend foundation", "Complete"],
            ["Phase 2", "Connect live football API provider & implement interactive CSV/Excel upload and column mapping", "Planned"],
            ["Phase 3", "Populate Overview, Player Analytics, Team Analytics, and League Insights with real data", "Planned"],
            ["Phase 4", "Implement Player Comparison radar/delta views, Performance Rankings, and Match Analysis", "Planned"],
            ["Phase 5", "Add automated statistical summaries, caching telemetry, and export options", "Planned"],
        ],
    )

    render_vertical_spacer("sm")
