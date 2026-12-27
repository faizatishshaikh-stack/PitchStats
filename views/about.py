"""9. About Project view — PitchStats architecture, stack, limitations, and status."""

from __future__ import annotations

import base64
from html import escape
from pathlib import Path

import streamlit as st

from components.cards import render_info_card
from components.layout import (
    render_clean_table,
    render_page_header,
    render_section_heading,
    render_vertical_spacer,
)
from config.settings import APP_NAME, APP_SUBTITLE, APP_TAGLINE, BRAND_LOGO_FULL_PATH
from config.theme import PALETTE
from services.data_service import DataSourceStatus


@st.cache_data(show_spinner=False)
def _load_brand_logo_uri(file_path: str, mtime_ns: int) -> str:
    _ = mtime_ns
    raw = Path(file_path).read_bytes()
    b64 = base64.b64encode(raw).decode("ascii")
    return f"data:image/jpeg;base64,{b64}"


def _swatch_cell(hex_code: str, name: str) -> str:
    return (
        f'__RAW__<span class="fppa-swatch" style="background-color:{hex_code};"></span>'
        f"{name} &nbsp;<code>{hex_code}</code>"
    )


def render(status: DataSourceStatus) -> None:
    """Render PitchStats documentation, architecture, datasets, and project status."""
    _ = status
    render_page_header(
        title="About Project",
        subtitle=f"{APP_NAME} — {APP_SUBTITLE}. {APP_TAGLINE}",
        section_group="Platform  /  Documentation",
    )

    if BRAND_LOGO_FULL_PATH.exists():
        full_src = _load_brand_logo_uri(
            str(BRAND_LOGO_FULL_PATH),
            BRAND_LOGO_FULL_PATH.stat().st_mtime_ns,
        )
        st.markdown(
            '<div style="background:#FFFFFF;border:1px solid #E5EAE5;border-radius:4px;'
            'padding:1.25rem;text-align:center;margin:0.15rem 0 0.5rem 0;">'
            f'<img src="{full_src}" alt="{escape(APP_NAME)} official logo" '
            'style="max-width:520px;width:100%;height:auto;display:block;margin:0 auto;border-radius:3px;" />'
            "</div>",
            unsafe_allow_html=True,
        )

    left, right = st.columns(2, gap="medium")
    with left:
        render_info_card(
            title=f"About {APP_NAME}",
            body=(
                f"{APP_NAME} is a structured, reproducible football analytics platform turning "
                "verified Premier League match, team, and player datasets into interactive visual "
                "insights. Frontend views, analytical modules, API integration, and reusable UI "
                "components are strictly separated for maintainability."
            ),
        )
    with right:
        render_info_card(
            title="Data Integrity & Coverage",
            body=(
                "Every statistic, chart, and automated finding is computed strictly from saved "
                "API-Football CSV snapshots — zero fabricated figures. Unavailable metrics (xG, xA, "
                "clearances, and per-match event stats) are omitted or marked N/A, and anomalous "
                ">38-appearance API records are excluded from single-season rankings."
            ),
            tinted=True,
        )

    render_section_heading("Technology Stack", meta="Minimal core dependencies")
    render_clean_table(
        headers=["Layer", "Technology", "Responsibility"],
        rows=[
            ["Frontend & Runtime", "Python, Streamlit", "Multipage navigation, responsive layout, caching, session state"],
            ["Data Analysis", "Pandas, NumPy", "Ingestion, cleaning, validation, correlations, aggregations"],
            ["Visualizations", "Plotly", "Interactive charts styled in the PitchStats white-and-green palette"],
            ["API Communication", "Requests", "Session-managed API-Football v3 client with error and quota handling"],
            ["Media Assets", "Pillow, public CDN", "Local caching of club emblems and player portraits (zero data quota)"],
            ["Datasets & Secrets", "CSV, Excel (openpyxl), python-dotenv", "Processed local snapshots, future CSV/Excel support, secure credentials"],
        ],
    )

    render_section_heading("Modular Project Architecture", meta="Separation of concerns")
    render_clean_table(
        headers=["Directory / Module", "Role"],
        rows=[
            ["__RAW__<code>app.py</code>", "Entry point, page config, global CSS injection, top bar, sidebar, and view routing"],
            ["__RAW__<code>config/</code>", "Design palette tokens, app branding, secure secrets, navigation registry"],
            ["__RAW__<code>components/</code>", "Global responsive CSS, top bar, sidebar, layout helpers, media cells, and Plotly chart builders"],
            ["__RAW__<code>views/</code>", "Nine dedicated sections: Overview, Player Analytics, Team Analytics, Comparison, League Insights, Rankings, Match Analysis, Data Insights, About"],
            ["__RAW__<code>services/</code>", "API-Football v3 client, response mappers, ingestion orchestrator, cache manager, local media cache"],
            ["__RAW__<code>data_processing/</code>", "Schemas, cleaning, validation, cached CSV storage, and reusable Pandas/NumPy analytics modules"],
            ["__RAW__<code>data/processed/</code>", "Saved Premier League snapshots and metadata (gitignored)"],
            ["__RAW__<code>data/media/</code>", "Locally cached club emblems and player portraits (gitignored)"],
            ["__RAW__<code>data/raw/</code>", "Staging folder for future historical CSV/Excel datasets (gitignored)"],
        ],
    )

    render_section_heading("Current Dataset & Known Limitations", meta="Premier League 2024–25")
    render_clean_table(
        headers=["Dataset / Feature", "Coverage", "Notes"],
        rows=[
            ["League Standings & Teams", "20 / 20 clubs", "Complete table, home/away splits, venue metadata, and club emblems"],
            ["Matches & Fixtures", "380 / 380 matches", "Full-time/half-time scores, venues, and referees; event stats (/fixtures/statistics) not yet cached"],
            ["Top Scorers & Assists", "League leaderboards", "5 multi-club/season API records (>38 appearances) flagged and excluded from single-season rankings"],
            ["Player Stat Profiles", "40 records (2 / 57 pages)", "Partial paginated sample protecting the 100 req/day free API quota; xG, xA, and clearances unavailable"],
            ["Live Odds & Historical CSVs", "Planned extension", "Odds disabled on current API plan; CSV/Excel ingestion architecture ready for historical enrichment"],
        ],
    )

    render_section_heading("Visual Design System", meta="Strict white-and-green palette")
    render_clean_table(
        headers=["Token", "Colour & Hex", "Usage"],
        rows=[
            ["Background", _swatch_cell(PALETTE["white"], "White"), "Primary page canvas, cards, chart backgrounds"],
            ["Primary Accent", _swatch_cell(PALETTE["primary_green"], "Primary Green"), "Brand mark, active nav bar, KPI accents, primary chart series"],
            ["Surface Tint", _swatch_cell(PALETTE["light_green"], "Light Green"), "Header banner, notice banners, table headers, subtle highlights"],
            ["Secondary Accent", _swatch_cell(PALETTE["secondary_green"], "Secondary Green"), "Chart accents, hover borders, subtle dividers"],
            ["Typography", _swatch_cell(PALETTE["dark_text"], "Dark Text"), "Headings, body text, and tabular metrics"],
            ["Hairline Borders", _swatch_cell(PALETTE["border"], "Borders"), "Card frames, section rules, table gridlines"],
        ],
    )

    render_section_heading("Project Status", meta="Delivery milestones")
    render_clean_table(
        headers=["Phase", "Scope", "Status"],
        rows=[
            ["Phase 1", "Project setup, modular architecture, navigation, white-and-green design system", "Complete"],
            ["Phase 2", "API-Football v3 client, ingestion, cleaning, validation, caching, and local media cache", "Complete"],
            ["Phase 3", "Overview Dashboard, League Insights, Team Analytics, and Match Analysis", "Complete"],
            ["Phase 4", "Player Analytics, Player Comparison, Performance Rankings, and Data Insights", "Complete"],
            ["Phase 5", "PitchStats branding, responsive refinements, documentation, and cleanup", "Complete"],
            ["Phase 6", "Future expansion: broader player pagination, per-match event stats, and historical CSV/Excel uploads", "Future"],
        ],
    )

    render_vertical_spacer("sm")
