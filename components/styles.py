"""Global CSS injection enforcing the strict white-and-green editorial design system.

All spacing, alignment, heading, sidebar, table, and card rules live here so
every page inherits identical rhythm without page-specific CSS overrides.
"""

from __future__ import annotations

import streamlit as st

from config.theme import BORDER_RADIUS_PX, FONT_FAMILY, PALETTE


def inject_global_styles() -> None:
    """Inject custom CSS once per run to style Streamlit chrome and reusable components."""
    css = f"""
<style>
:root {{
    --color-white: {PALETTE["white"]};
    --color-primary: {PALETTE["primary_green"]};
    --color-light: {PALETTE["light_green"]};
    --color-secondary: {PALETTE["secondary_green"]};
    --color-text: {PALETTE["dark_text"]};
    --color-muted: {PALETTE["muted_text"]};
    --color-subtle: {PALETTE["subtle_text"]};
    --color-border: {PALETTE["border"]};
    --color-border-strong: {PALETTE["soft_border"]};
    --radius: {BORDER_RADIUS_PX}px;
    --sidebar-inset-x: 0.75rem;
    --space-section-top: 2rem;
    --space-section-bottom: 1rem;
    --space-card-y: 1.15rem;
    --space-card-x: 1.3rem;
}}

html, body, [class*="css"] {{
    font-family: {FONT_FAMILY};
    color: var(--color-text);
}}

/* Main application canvas */
.stApp {{
    background-color: var(--color-white);
    color: var(--color-text);
}}

/* Clean slim top chrome (keeps sidebar toggle accessible) */
header[data-testid="stHeader"] {{
    background-color: var(--color-white);
    border-bottom: 1px solid var(--color-border);
    height: 2.25rem !important;
    min-height: 2.25rem !important;
}}

/* Hide deploy button & footer noise; keep sidebar collapse toggle accessible */
[data-testid="stDeployButton"],
footer,
#MainMenu {{
    visibility: hidden;
}}

/* Main content container rhythm — tight, natural spacing below top bar, centered when wide */
section.main,
section[data-testid="stMain"] {{
    flex: 1 1 auto !important;
    min-width: 0 !important;
    width: 100% !important;
    overflow-x: clip !important;
}}

/* Ensure Plotly visualizations always fit available viewport width */
.stApp [data-testid="stPlotlyChart"],
.stApp .js-plotly-plot,
.stApp .plotly {{
    width: 100% !important;
    max-width: 100% !important;
}}

/* Mobile-only section selector (hidden on desktop & tablet landscape >768px) */
.st-key-pm_mobile_nav_box {{
    display: none !important;
}}

.stApp .pm-mobile-nav-label {{
    font-size: 0.66rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.085em;
    color: var(--color-primary);
    margin: 0 0 0.28rem 0;
    line-height: 1.2;
}}

.block-container,
div[data-testid="stMainBlockContainer"] {{
    padding-top: 2.65rem !important;
    padding-bottom: 2.2rem !important;
    padding-left: 2.3rem !important;
    padding-right: 2.3rem !important;
    margin-left: auto !important;
    margin-right: auto !important;
    width: 100% !important;
    max-width: 1400px !important;
}}

/* Collapse style-only markdown wrapper so it adds no phantom flex gap above the brand header */
.stApp div[data-testid="stElementContainer"]:has([data-testid="stMarkdownContainer"] > style:only-child),
.stApp div[data-testid="stElementContainer"]:has([data-testid="stMarkdownContainer"] > p > style:only-child) {{
    display: none !important;
    margin: 0 !important;
    padding: 0 !important;
    height: 0 !important;
}}

/* Predictable vertical spacing between stacked blocks in main canvas */
.stApp .block-container > div[data-testid="stVerticalBlock"],
.stApp div[data-testid="stMainBlockContainer"] > div[data-testid="stVerticalBlock"] {{
    gap: 0.68rem;
}}

/* ============================================================
   GLOBAL BRAND HEADER (slim ~70px desktop bar across all pages)
   ============================================================ */
.stApp .pm-brand-header {{
    display: flex;
    align-items: center;
    justify-content: flex-start;
    gap: 1rem;
    min-height: 68px;
    padding: 0.65rem 0.15rem 0.72rem 0.15rem;
    margin: 0;
    background-color: var(--color-white);
    border-bottom: 1px solid var(--color-border);
}}

.stApp .pm-brand-header-logo {{
    display: block;
    height: 46px;
    width: auto;
    max-width: 132px;
    object-fit: contain;
    flex-shrink: 0;
}}

.stApp .pm-brand-header-divider {{
    width: 1px;
    height: 30px;
    background-color: var(--color-border-strong);
    flex-shrink: 0;
}}

.stApp .pm-brand-header-copy {{
    display: flex;
    align-items: baseline;
    flex-wrap: wrap;
    gap: 0.35rem 0.85rem;
    min-width: 0;
}}

.stApp .pm-brand-header-name {{
    font-size: 1.38rem;
    font-weight: 700;
    letter-spacing: -0.025em;
    color: var(--color-text);
    line-height: 1.15;
    white-space: nowrap;
}}

.stApp .pm-brand-header-tagline {{
    font-size: 0.88rem;
    font-weight: 500;
    font-style: italic;
    color: var(--color-primary);
    line-height: 1.25;
}}

/* Compact sidebar top label (replaces duplicated full branding) */
.pm-sidebar-heading {{
    font-size: 0.7rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.1em;
    color: var(--color-primary);
    padding: 0.35rem var(--sidebar-inset-x) 0.7rem calc(var(--sidebar-inset-x) + 3px);
    margin: 0 0 0.35rem 0;
    border-bottom: 1px solid var(--color-border);
    line-height: 1.2;
}}

/* ============================================================
   TOP NAVIGATION BAR (shared across all 9 PitchStats pages)
   ============================================================ */
.stApp .pm-topbar {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 0.75rem;
    padding: 0.56rem 1.05rem;
    margin: 0;
    background-color: var(--color-white);
    border: 1px solid var(--color-border);
    border-radius: var(--radius);
}}

.stApp .pm-topbar-crumb {{
    display: inline-flex;
    align-items: center;
    gap: 0.45rem;
    font-size: 0.81rem;
    line-height: 1.2;
}}

.stApp .pm-topbar-group {{
    font-weight: 600;
    color: var(--color-subtle);
}}

.stApp .pm-topbar-sep {{
    color: var(--color-border-strong);
    font-weight: 400;
}}

.stApp .pm-topbar-current {{
    font-weight: 700;
    color: var(--color-text);
}}

.stApp .pm-topbar-meta {{
    display: inline-flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 0.75rem;
    font-size: 0.76rem;
    line-height: 1.2;
}}

.stApp .pm-topbar-item {{
    display: inline-flex;
    align-items: center;
    gap: 0.35rem;
}}

.stApp .pm-topbar-key {{
    color: var(--color-subtle);
    font-weight: 500;
}}

.stApp .pm-topbar-val {{
    color: var(--color-text);
    font-weight: 600;
    font-variant-numeric: tabular-nums;
}}

.stApp .pm-topbar-divider {{
    width: 1px;
    height: 13px;
    background-color: var(--color-border);
    display: inline-block;
}}

/* Native bordered Streamlit containers (chart & panel frames) */
[data-testid="stVerticalBlockBorderWrapper"] {{
    border: 1px solid var(--color-border) !important;
    border-radius: var(--radius) !important;
    background-color: var(--color-white);
    padding: 0.95rem 1.05rem !important;
}}

/* ============================================================
   SIDEBAR — uniform spacing, fixed icon axis, crisp alignment
   Only reserve width when expanded; collapse cleanly to 0px.
   ============================================================ */
section[data-testid="stSidebar"] {{
    background-color: var(--color-white);
    transition: min-width 180ms ease, max-width 180ms ease, width 180ms ease;
}}

@media (min-width: 769px) {{
    section[data-testid="stSidebar"][aria-expanded="true"] {{
        border-right: 1px solid var(--color-border);
        min-width: 274px !important;
        max-width: 292px !important;
    }}

    section[data-testid="stSidebar"][aria-expanded="false"] {{
        min-width: 0 !important;
        max-width: 0 !important;
        width: 0 !important;
        border-right: none !important;
        padding: 0 !important;
        margin: 0 !important;
        overflow: hidden !important;
    }}
}}

section[data-testid="stSidebar"] > div:first-child {{
    padding: 0.85rem 0.95rem 1.2rem 0.95rem !important;
}}

/* Control sidebar item rhythm reliably across Streamlit versions via flex gap */
section[data-testid="stSidebar"] [data-testid="stVerticalBlock"] {{
    gap: 0.42rem !important;
}}

section[data-testid="stSidebar"] [data-testid="stElementContainer"] {{
    margin: 0 !important;
    padding: 0 !important;
    height: auto !important;
    min-height: 0 !important;
    overflow: visible !important;
    position: relative !important;
}}

/* Neutralize Streamlit's default markdown bottom margin inside sidebar headings/brand */
section[data-testid="stSidebar"] div[data-testid="stMarkdown"],
section[data-testid="stSidebar"] div[data-testid="stMarkdownContainer"] {{
    margin: 0 !important;
    padding: 0 !important;
    height: auto !important;
    min-height: 0 !important;
    overflow: visible !important;
    display: block !important;
}}

/* Sidebar brand block */
.fppa-brand {{
    display: flex;
    align-items: center;
    gap: 0.78rem;
    padding: 0.35rem var(--sidebar-inset-x) 1.15rem var(--sidebar-inset-x);
    margin: 0 0 1.05rem 0;
    border-bottom: 1px solid var(--color-border);
}}

.fppa-brand--stacked {{
    flex-direction: column;
    align-items: center;
    text-align: center;
    gap: 0.55rem;
    padding: 0.35rem 0.5rem 1.1rem 0.5rem;
}}

.fppa-brand-logo-img {{
    display: block;
    width: auto;
    height: auto;
    max-width: 158px;
    max-height: 64px;
    object-fit: contain;
}}

.fppa-brand-text--center {{
    align-items: center;
    text-align: center;
}}

.fppa-brand-mark {{
    width: 38px;
    height: 38px;
    flex-shrink: 0;
    background-color: var(--color-primary);
    border-radius: 6px;
    display: flex;
    align-items: center;
    justify-content: center;
}}

.fppa-brand-text {{
    display: flex;
    flex-direction: column;
    justify-content: center;
    min-width: 0;
}}

.fppa-brand-title {{
    font-size: 0.97rem;
    font-weight: 700;
    color: var(--color-text);
    line-height: 1.2;
    letter-spacing: -0.015em;
}}

.fppa-brand-subtitle {{
    font-size: 0.68rem;
    font-weight: 500;
    color: var(--color-muted);
    line-height: 1.28;
    margin-top: 0.14rem;
}}

/* Sidebar group labels aligned to exact same left axis as nav button border+padding */
.fppa-nav-group {{
    display: block !important;
    position: relative;
    z-index: 1;
    font-size: 0.65rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.09em;
    color: var(--color-subtle);
    padding: 0.9rem var(--sidebar-inset-x) 0.48rem calc(var(--sidebar-inset-x) + 3px);
    margin: 0.95rem 0 0.35rem 0;
    border-top: 1px solid var(--color-border);
    line-height: 1.35;
    clear: both;
}}

.fppa-nav-group--first {{
    border-top: none;
    margin: 0.4rem 0 0.35rem 0;
    padding: 0.35rem var(--sidebar-inset-x) 0.48rem calc(var(--sidebar-inset-x) + 3px);
}}

/* Sidebar navigation buttons — consistent height, fixed icon slot, equal gap */
section[data-testid="stSidebar"] .stButton {{
    margin: 0 !important;
    padding: 0 !important;
    width: 100%;
    position: relative;
}}

section[data-testid="stSidebar"] .stButton > button {{
    width: 100% !important;
    min-height: 40px !important;
    height: auto !important;
    padding: 0.55rem var(--sidebar-inset-x) !important;
    margin: 0 !important;
    display: flex !important;
    align-items: center !important;
    justify-content: flex-start !important;
    gap: 0.68rem !important;
    text-align: left !important;
    border-radius: var(--radius) !important;
    box-shadow: none !important;
    line-height: 1.2 !important;
    transition: background-color 120ms ease, color 120ms ease, border-color 120ms ease;
}}

/* Force inner button wrapper div (Streamlit 1.40+) onto one exact horizontal axis */
section[data-testid="stSidebar"] .stButton > button > div:not([data-testid="stMarkdownContainer"]),
section[data-testid="stSidebar"] .stButton > button > span:not([data-testid="stIconMaterial"]) {{
    display: inline-flex !important;
    align-items: center !important;
    justify-content: flex-start !important;
    gap: 0.68rem !important;
    width: 100% !important;
    margin: 0 !important;
    padding: 0 !important;
    line-height: 1 !important;
}}

/* Fixed-size icon container so every label starts on the exact same vertical line */
section[data-testid="stSidebar"] .stButton > button [data-testid="stIconMaterial"] {{
    font-size: 1.125rem !important;
    width: 20px !important;
    min-width: 20px !important;
    max-width: 20px !important;
    height: 20px !important;
    line-height: 20px !important;
    margin: 0 !important;
    padding: 0 !important;
    display: inline-flex !important;
    align-items: center !important;
    justify-content: center !important;
    flex: 0 0 20px !important;
    color: inherit !important;
}}

section[data-testid="stSidebar"] .stButton > button [data-testid="stMarkdownContainer"] {{
    display: inline-flex !important;
    align-items: center !important;
    margin: 0 !important;
    padding: 0 !important;
    flex: 1 1 auto !important;
    min-width: 0 !important;
}}

section[data-testid="stSidebar"] .stButton > button [data-testid="stMarkdownContainer"] p {{
    margin: 0 !important;
    padding: 0 !important;
    font-size: 0.855rem !important;
    line-height: 1.2 !important;
    color: inherit !important;
    white-space: nowrap !important;
    overflow: hidden !important;
    text-overflow: ellipsis !important;
}}

/* Inactive state: dark charcoal icon + text */
section[data-testid="stSidebar"] .stButton > button[kind="secondary"] {{
    background-color: transparent !important;
    color: var(--color-text) !important;
    border: 1px solid transparent !important;
    border-left: 3px solid transparent !important;
    font-weight: 500 !important;
}}

section[data-testid="stSidebar"] .stButton > button[kind="secondary"]:hover {{
    background-color: var(--color-light) !important;
    color: var(--color-primary) !important;
    border-color: transparent !important;
    border-left: 3px solid var(--color-border-strong) !important;
}}

/* Active state: subtle light-green surface + primary-green icon/text + left accent */
section[data-testid="stSidebar"] .stButton > button[kind="primary"] {{
    background-color: var(--color-light) !important;
    color: var(--color-primary) !important;
    border: 1px solid var(--color-border) !important;
    border-left: 3px solid var(--color-primary) !important;
    font-weight: 600 !important;
}}

section[data-testid="stSidebar"] .stButton > button[kind="primary"]:hover {{
    background-color: var(--color-light) !important;
    color: var(--color-primary) !important;
    border: 1px solid var(--color-border-strong) !important;
    border-left: 3px solid var(--color-primary) !important;
}}

section[data-testid="stSidebar"] .stButton > button:focus {{
    box-shadow: none !important;
    outline: 1px solid var(--color-secondary) !important;
    outline-offset: 0px !important;
}}

/* ============================================================
   MAIN CONTENT BUTTONS
   ============================================================ */
.stApp .block-container .stButton > button {{
    min-height: 38px;
    border-radius: var(--radius);
    border: 1px solid var(--color-border-strong);
    background-color: var(--color-white);
    color: var(--color-text);
    font-size: 0.83rem;
    font-weight: 600;
    padding: 0.48rem 0.95rem;
    box-shadow: none;
    transition: background-color 120ms ease, border-color 120ms ease, color 120ms ease;
}}

.stApp .block-container .stButton > button:hover {{
    background-color: var(--color-light);
    border-color: var(--color-primary);
    color: var(--color-primary);
}}

/* ============================================================
   PAGE HEADER — reset Streamlit h1/p defaults cleanly
   ============================================================ */
.stApp .fppa-page-header {{
    background-color: var(--color-light);
    border: 1px solid var(--color-border);
    border-left: 4px solid var(--color-primary);
    border-radius: var(--radius);
    padding: 0.98rem 1.35rem 0.98rem 1.4rem;
    margin: 0 0 0.45rem 0;
}}

.stApp .fppa-breadcrumb {{
    font-size: 0.7rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.085em;
    color: var(--color-primary);
    margin: 0 0 0.4rem 0;
    line-height: 1.2;
}}

.stApp .fppa-page-header-row {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 1.25rem;
    flex-wrap: wrap;
}}

.stApp [data-testid="stMarkdownContainer"] .fppa-page-header h1.fppa-page-title,
.stApp .fppa-page-header h1.fppa-page-title {{
    font-size: 1.72rem !important;
    font-weight: 700 !important;
    letter-spacing: -0.025em !important;
    color: var(--color-text) !important;
    margin: 0 !important;
    padding: 0 !important;
    line-height: 1.2 !important;
}}

.stApp [data-testid="stMarkdownContainer"] .fppa-page-header p.fppa-page-subtitle,
.stApp .fppa-page-header p.fppa-page-subtitle {{
    font-size: 0.9rem !important;
    color: var(--color-muted) !important;
    margin: 0.48rem 0 0 0 !important;
    padding: 0 !important;
    line-height: 1.5 !important;
    max-width: 780px;
}}

/* Status badges */
.fppa-badge {{
    display: inline-flex;
    align-items: center;
    font-size: 0.72rem;
    font-weight: 600;
    padding: 0.34rem 0.75rem;
    border-radius: var(--radius);
    border: 1px solid var(--color-primary);
    background-color: var(--color-white);
    color: var(--color-primary);
    white-space: nowrap;
    letter-spacing: 0.015em;
    line-height: 1.2;
}}

.fppa-badge--neutral {{
    background-color: var(--color-white);
    border-color: var(--color-border-strong);
    color: var(--color-muted);
}}

/* ============================================================
   SECTION HEADINGS — generous gap from left green accent line
   ============================================================ */
.stApp .fppa-section-heading {{
    margin: var(--space-section-top) 0 var(--space-section-bottom) 0;
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 0.65rem;
    border-bottom: 1px solid var(--color-border);
    padding: 0 0 0.6rem 0;
}}

.stApp [data-testid="stMarkdownContainer"] .fppa-section-heading h2.fppa-section-title,
.stApp .fppa-section-heading h2.fppa-section-title {{
    font-size: 1.03rem !important;
    font-weight: 700 !important;
    color: var(--color-text) !important;
    letter-spacing: -0.01em !important;
    margin: 0 !important;
    padding: 0.08rem 0 0.08rem 0.9rem !important;
    border-left: 3px solid var(--color-primary) !important;
    line-height: 1.3 !important;
}}

.stApp .fppa-section-meta {{
    font-size: 0.76rem;
    font-weight: 500;
    color: var(--color-subtle);
    line-height: 1.3;
}}

/* ============================================================
   KPI CARDS — uniform height and generous internal breathing room
   ============================================================ */
.stApp .fppa-kpi-card {{
    background-color: var(--color-white);
    border: 1px solid var(--color-border);
    border-top: 3px solid var(--color-primary);
    border-radius: var(--radius);
    padding: var(--space-card-y) var(--space-card-x);
    min-height: 118px;
    height: 100%;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    transition: border-color 140ms ease, background-color 140ms ease;
}}

.stApp .fppa-kpi-card:hover {{
    border-color: var(--color-secondary);
    background-color: #F9FCF8;
}}

.stApp .fppa-kpi-label {{
    font-size: 0.7rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.075em;
    color: var(--color-primary);
    margin: 0 0 0.55rem 0;
    line-height: 1.25;
}}

.stApp .fppa-kpi-value {{
    font-size: 1.8rem;
    font-weight: 700;
    color: var(--color-text);
    font-variant-numeric: tabular-nums;
    letter-spacing: -0.025em;
    line-height: 1.12;
    margin: 0 0 0.5rem 0;
}}

.stApp .fppa-kpi-value--empty {{
    color: var(--color-subtle);
}}

.stApp .fppa-kpi-caption {{
    font-size: 0.78rem;
    color: var(--color-muted);
    line-height: 1.38;
    margin: 0;
}}

/* ============================================================
   INFORMATION CARDS
   ============================================================ */
.stApp .fppa-card {{
    background-color: var(--color-white);
    border: 1px solid var(--color-border);
    border-radius: var(--radius);
    padding: var(--space-card-y) var(--space-card-x);
    height: 100%;
}}

.stApp .fppa-card--tinted {{
    background-color: var(--color-light);
}}

.stApp .fppa-card-title {{
    font-size: 0.92rem;
    font-weight: 700;
    color: var(--color-text);
    margin: 0 0 0.45rem 0;
    line-height: 1.3;
}}

.stApp [data-testid="stMarkdownContainer"] .fppa-card p.fppa-card-body,
.stApp .fppa-card p.fppa-card-body {{
    font-size: 0.85rem !important;
    color: var(--color-muted) !important;
    line-height: 1.56 !important;
    margin: 0 !important;
    padding: 0 !important;
}}

.stApp .fppa-card-list {{
    margin: 0.6rem 0 0 0;
    padding-left: 1.2rem;
    font-size: 0.83rem;
    color: var(--color-muted);
    line-height: 1.72;
}}

/* ============================================================
   HIGHLIGHT CARDS (with club emblems & player portraits)
   ============================================================ */
.stApp .fppa-highlight-card {{
    background-color: var(--color-white);
    border: 1px solid var(--color-border);
    border-radius: var(--radius);
    padding: 1.1rem 1.2rem;
    height: 100%;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    transition: border-color 140ms ease;
}}

.stApp .fppa-highlight-card:hover {{
    border-color: var(--color-secondary);
}}

.stApp .fppa-highlight-card--tinted {{
    background-color: var(--color-light);
}}

.stApp .fppa-highlight-top {{
    display: flex;
    align-items: center;
    gap: 0.85rem;
    margin-bottom: 0.72rem;
}}

.stApp .fppa-highlight-media {{
    display: flex;
    align-items: center;
    gap: 0.3rem;
    flex-shrink: 0;
}}

.stApp .fppa-highlight-text {{
    min-width: 0;
}}

.stApp .fppa-highlight-label {{
    font-size: 0.68rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.075em;
    color: var(--color-primary);
    margin: 0 0 0.22rem 0;
    line-height: 1.2;
}}

.stApp .fppa-highlight-value {{
    font-size: 1.02rem;
    font-weight: 700;
    color: var(--color-text);
    line-height: 1.25;
    font-variant-numeric: tabular-nums;
}}

.stApp .fppa-highlight-detail {{
    font-size: 0.8rem;
    color: var(--color-muted);
    line-height: 1.45;
    border-top: 1px solid var(--color-border);
    padding-top: 0.55rem;
}}

/* ============================================================
   ENTITY PROFILE CARD (reusable across Player / Team pages)
   ============================================================ */
.stApp .fppa-profile-card {{
    display: flex;
    align-items: center;
    gap: 1.25rem;
    background-color: var(--color-light);
    border: 1px solid var(--color-border);
    border-left: 4px solid var(--color-primary);
    border-radius: var(--radius);
    padding: 1.2rem 1.45rem;
    flex-wrap: wrap;
}}

.stApp .fppa-profile-avatar {{
    flex-shrink: 0;
    display: flex;
    align-items: center;
}}

.stApp .fppa-profile-main {{
    flex: 1 1 200px;
    min-width: 0;
}}

.stApp .fppa-profile-title {{
    font-size: 1.22rem;
    font-weight: 700;
    color: var(--color-text);
    line-height: 1.25;
}}

.stApp .fppa-profile-club {{
    display: flex;
    align-items: center;
    gap: 0.45rem;
    font-size: 0.84rem;
    font-weight: 600;
    color: var(--color-primary);
    margin-top: 0.3rem;
}}

.stApp .fppa-profile-subtitle {{
    font-size: 0.81rem;
    color: var(--color-muted);
    margin-top: 0.25rem;
}}

.stApp .fppa-profile-stats {{
    display: flex;
    gap: 1.5rem;
    flex-wrap: wrap;
}}

.stApp .fppa-profile-stat {{
    display: flex;
    flex-direction: column;
    align-items: flex-end;
}}

.stApp .fppa-profile-stat-val {{
    font-size: 1.28rem;
    font-weight: 700;
    color: var(--color-text);
    font-variant-numeric: tabular-nums;
    line-height: 1.15;
}}

.stApp .fppa-profile-stat-lbl {{
    font-size: 0.68rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: var(--color-subtle);
    margin-top: 0.15rem;
}}

/* ============================================================
   EMPTY STATES
   ============================================================ */
.stApp .fppa-empty-state {{
    background-color: var(--color-light);
    border: 1px solid var(--color-border);
    border-left: 3px solid var(--color-primary);
    border-radius: var(--radius);
    padding: 1.4rem 1.55rem;
    margin: 0.35rem 0 0.75rem 0;
}}

.stApp .fppa-empty-eyebrow {{
    font-size: 0.68rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.085em;
    color: var(--color-primary);
    margin: 0 0 0.38rem 0;
    line-height: 1.2;
}}

.stApp .fppa-empty-title {{
    font-size: 1.02rem;
    font-weight: 700;
    color: var(--color-text);
    margin: 0 0 0.42rem 0;
    line-height: 1.3;
}}

.stApp [data-testid="stMarkdownContainer"] .fppa-empty-state p.fppa-empty-message,
.stApp .fppa-empty-state p.fppa-empty-message {{
    font-size: 0.86rem !important;
    color: var(--color-muted) !important;
    line-height: 1.56 !important;
    max-width: 820px;
    margin: 0 !important;
    padding: 0 !important;
}}

.stApp .fppa-empty-meta {{
    margin-top: 0.78rem;
    font-size: 0.76rem;
    color: var(--color-subtle);
    line-height: 1.4;
}}

/* ============================================================
   CHART FRAMES & HEADERS
   ============================================================ */
.stApp .fppa-chart-frame {{
    background-color: var(--color-white);
    border: 1px solid var(--color-border);
    border-radius: var(--radius);
    padding: 1.15rem 1.25rem;
    height: 100%;
}}

.stApp .fppa-chart-frame-head {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 0.6rem 0.9rem;
    margin-bottom: 0.65rem;
    background-color: var(--color-light);
    border: 1px solid var(--color-border);
    border-radius: var(--radius);
    gap: 0.75rem;
}}

.stApp .fppa-chart-frame-title {{
    font-size: 0.9rem;
    font-weight: 700;
    color: var(--color-text);
    line-height: 1.25;
}}

.stApp .fppa-chart-frame-type {{
    font-size: 0.67rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.07em;
    color: var(--color-primary);
    white-space: nowrap;
}}

.stApp .fppa-chart-canvas {{
    border: 1px dashed var(--color-border-strong);
    background-color: var(--color-light);
    border-radius: var(--radius);
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    text-align: center;
    padding: 1.5rem 1.25rem;
}}

.stApp .fppa-chart-canvas-title {{
    font-size: 0.85rem;
    font-weight: 600;
    color: var(--color-text);
    margin: 0 0 0.3rem 0;
}}

.stApp .fppa-chart-canvas-desc {{
    font-size: 0.78rem;
    color: var(--color-subtle);
    max-width: 360px;
    line-height: 1.48;
}}

/* Refined radio toggle & checkbox alignment */
.stApp div[data-testid="stRadio"] > div[role="radiogroup"] {{
    gap: 0.6rem;
    padding: 0.1rem 0 0.25rem 0;
}}

.stApp div[data-testid="stRadio"] label {{
    font-size: 0.81rem;
    font-weight: 500;
    color: var(--color-muted);
    align-items: center;
}}

.stApp div[data-testid="stCheckbox"] {{
    padding-top: 0.18rem;
    padding-bottom: 0.18rem;
}}

/* ============================================================
   TABLES — consistent padding, vertical centering, aligned numbers
   ============================================================ */
.stApp .fppa-table-wrap {{
    width: 100%;
    max-width: 100%;
    overflow-x: auto;
    -webkit-overflow-scrolling: touch;
    border: 1px solid var(--color-border);
    border-radius: var(--radius);
    background-color: var(--color-white);
    margin: 0.15rem 0 0.3rem 0;
}}

.stApp .fppa-table {{
    width: 100%;
    border-collapse: collapse;
    font-size: 0.83rem;
    font-variant-numeric: tabular-nums;
}}

.stApp .fppa-table th {{
    background-color: var(--color-light);
    color: var(--color-muted);
    font-weight: 700;
    font-size: 0.69rem;
    text-transform: uppercase;
    letter-spacing: 0.065em;
    text-align: left;
    padding: 0.72rem 0.9rem;
    border-bottom: 1px solid var(--color-border-strong);
    white-space: nowrap;
    vertical-align: middle;
}}

.stApp .fppa-table td {{
    padding: 0.65rem 0.9rem;
    border-bottom: 1px solid var(--color-border);
    color: var(--color-text);
    vertical-align: middle;
    line-height: 1.5;
}}

.stApp .fppa-table th.fppa-col-right,
.stApp .fppa-table td.fppa-col-right {{
    text-align: right;
}}

.stApp .fppa-table th.fppa-col-center,
.stApp .fppa-table td.fppa-col-center {{
    text-align: center;
}}

.stApp .fppa-table tbody tr:last-child td {{
    border-bottom: none;
}}

.stApp .fppa-table tbody tr {{
    transition: background-color 110ms ease;
}}

.stApp .fppa-table tbody tr:hover td {{
    background-color: var(--color-light);
}}

/* Subtle league tier row markers (strictly white & green palette) */
.stApp .fppa-table tbody tr.fppa-row--top4 td:first-child {{
    box-shadow: inset 3px 0 0 var(--color-primary);
}}

.stApp .fppa-table tbody tr.fppa-row--relegation td {{
    background-color: #F9FCF8;
}}

.stApp .fppa-table tbody tr.fppa-row--relegation td:first-child {{
    box-shadow: inset 3px 0 0 var(--color-border-strong);
}}

/* Subtle legend swatch strip under standings tables */
.stApp .fppa-tier-legend {{
    display: flex;
    align-items: center;
    gap: 1.15rem;
    flex-wrap: wrap;
    font-size: 0.74rem;
    color: var(--color-muted);
    margin: 0.45rem 0 0 0.1rem;
}}

.stApp .fppa-tier-legend-item {{
    display: inline-flex;
    align-items: center;
    gap: 0.4rem;
}}

.stApp .fppa-tier-bar {{
    display: inline-block;
    width: 10px;
    height: 10px;
    border-radius: 2px;
}}

.stApp .fppa-tier-bar--top4 {{
    background-color: var(--color-primary);
}}

.stApp .fppa-tier-bar--rel {{
    background-color: var(--color-border-strong);
}}

.stApp .fppa-table code {{
    display: inline-block;
    font-size: 0.77rem;
    line-height: 1.35;
    color: var(--color-primary);
    background-color: var(--color-light);
    padding: 0.14rem 0.42rem;
    margin: 0.1rem 0.05rem;
    border-radius: 3px;
    border: 1px solid var(--color-border);
}}

/* Entity media cells */
.stApp .fppa-team-cell {{
    display: inline-flex;
    align-items: center;
    gap: 0.62rem;
    white-space: nowrap;
    vertical-align: middle;
}}

.stApp .fppa-team-logo {{
    object-fit: contain;
    flex-shrink: 0;
    display: block;
}}

.stApp .fppa-player-cell {{
    display: inline-flex;
    align-items: center;
    gap: 0.72rem;
    min-width: 175px;
    vertical-align: middle;
}}

.stApp .fppa-player-photo {{
    border-radius: 50%;
    object-fit: cover;
    object-position: top center;
    background-color: var(--color-light);
    border: 1px solid var(--color-border-strong);
    flex-shrink: 0;
    display: block;
}}

.stApp .fppa-player-meta {{
    display: flex;
    flex-direction: column;
    justify-content: center;
    min-width: 0;
}}

.stApp .fppa-player-club {{
    display: inline-flex;
    align-items: center;
    gap: 0.35rem;
    font-size: 0.74rem;
    color: var(--color-muted);
    margin-top: 0.14rem;
    line-height: 1.2;
    white-space: nowrap;
}}

.stApp .fppa-entity-name {{
    color: var(--color-text);
    line-height: 1.25;
}}

.stApp .fppa-entity-name--bold {{
    font-weight: 600;
}}

/* Rank badge */
.stApp .fppa-rank-chip {{
    display: inline-flex;
    align-items: center;
    justify-content: center;
    min-width: 24px;
    height: 24px;
    padding: 0 0.25rem;
    font-size: 0.78rem;
    font-weight: 600;
    color: var(--color-muted);
    border-radius: 3px;
    font-variant-numeric: tabular-nums;
    vertical-align: middle;
}}

.stApp .fppa-rank-chip--top {{
    background-color: var(--color-light);
    border: 1px solid var(--color-border-strong);
    color: var(--color-primary);
    font-weight: 700;
}}

/* Compact W / D / L form pills (strictly white & green palette) */
.stApp .fppa-form-strip {{
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 0.22rem;
    white-space: nowrap;
    vertical-align: middle;
}}

.stApp .fppa-form-pill {{
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 19px;
    height: 19px;
    border-radius: 3px;
    font-size: 0.66rem;
    font-weight: 700;
    line-height: 1;
}}

.stApp .fppa-form-pill--w {{
    background-color: var(--color-primary);
    color: var(--color-white);
}}

.stApp .fppa-form-pill--d {{
    background-color: var(--color-light);
    color: var(--color-muted);
    border: 1px solid var(--color-border-strong);
}}

.stApp .fppa-form-pill--l {{
    background-color: var(--color-white);
    color: var(--color-subtle);
    border: 1px solid var(--color-border);
}}

/* Palette swatch row */
.stApp .fppa-swatch {{
    display: inline-block;
    width: 14px;
    height: 14px;
    border-radius: 2px;
    border: 1px solid var(--color-border-strong);
    vertical-align: middle;
    margin-right: 0.5rem;
}}

/* Table subheader label */
.stApp .fppa-subtable-head {{
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    margin: 0.1rem 0 0.55rem 0;
    padding: 0 0.1rem;
}}

.stApp .fppa-subtable-title {{
    font-size: 0.92rem;
    font-weight: 700;
    color: var(--color-text);
}}

.stApp .fppa-subtable-meta {{
    font-size: 0.72rem;
    color: var(--color-subtle);
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.055em;
}}

/* Filter bar note */
.stApp .fppa-filter-note {{
    font-size: 0.78rem;
    color: var(--color-subtle);
    margin: 0.15rem 0 0.55rem 0;
    line-height: 1.4;
}}

/* Inputs & expanders */
.stApp .stSelectbox label,
.stApp .stMultiSelect label,
.stApp .stTextInput label,
.stApp .stSlider label {{
    font-size: 0.78rem;
    font-weight: 600;
    color: var(--color-muted);
    margin-bottom: 0.3rem;
}}

.stApp div[data-testid="stExpander"] {{
    border: 1px solid var(--color-border);
    border-radius: var(--radius);
    background-color: var(--color-white);
    margin-top: 0.35rem;
}}

.stApp div[data-testid="stExpander"] summary {{
    font-weight: 600;
    font-size: 0.85rem;
    color: var(--color-text);
    padding: 0.65rem 0.9rem;
}}

/* Footer */
.stApp .fppa-footer {{
    margin-top: 2.8rem;
    padding: 1rem 0.1rem 0 0.1rem;
    border-top: 1px solid var(--color-border);
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 0.6rem;
    font-size: 0.75rem;
    color: var(--color-subtle);
}}

/* Spacing helpers */
.fppa-spacer-sm {{
    height: 0.85rem;
}}

.fppa-spacer-md {{
    height: 1.35rem;
}}

/* Reusable compact notice banner (coverage / integrity notes) */
.stApp .pm-notice-banner {{
    background-color: var(--color-light);
    border: 1px solid var(--color-border);
    border-left: 3px solid var(--color-secondary);
    border-radius: var(--radius);
    padding: 0.68rem 1rem;
    font-size: 0.8rem;
    line-height: 1.48;
    color: var(--color-muted);
    margin: 0.1rem 0 0.25rem 0;
}}

.stApp .pm-notice-banner strong {{
    color: var(--color-text);
}}

/* ============================================================
   RESPONSIVE BREAKPOINTS (tablet & mobile)
   ============================================================ */
@media (max-width: 1024px) {{
    .block-container,
    div[data-testid="stMainBlockContainer"] {{
        padding-left: 1.45rem !important;
        padding-right: 1.45rem !important;
    }}

    /* Wrap multi-column rows cleanly on tablet (e.g. 4 KPIs -> neat 2x2 grid) */
    .stApp div[data-testid="stMainBlockContainer"] div[data-testid="stHorizontalBlock"] {{
        flex-wrap: wrap !important;
        gap: 0.75rem !important;
    }}

    .stApp div[data-testid="stMainBlockContainer"] div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"] {{
        min-width: min(100%, 220px) !important;
        flex: 1 1 calc(50% - 0.75rem) !important;
    }}

    .stApp .pm-brand-header {{
        min-height: 60px;
        gap: 0.8rem;
    }}

    .stApp .pm-brand-header-logo {{
        height: 40px;
    }}

    .stApp .pm-brand-header-name {{
        font-size: 1.24rem;
    }}

    .stApp .pm-brand-header-tagline {{
        font-size: 0.82rem;
    }}

    .stApp [data-testid="stMarkdownContainer"] .fppa-page-header h1.fppa-page-title,
    .stApp .fppa-page-header h1.fppa-page-title {{
        font-size: 1.52rem !important;
    }}

    .stApp .fppa-kpi-value {{
        font-size: 1.58rem;
    }}
}}

@media (min-width: 769px) and (max-width: 1024px) {{
    section[data-testid="stSidebar"][aria-expanded="true"] {{
        min-width: 244px !important;
        max-width: 262px !important;
    }}
}}

@media (max-width: 768px) {{
    /* Comfortable mobile header chrome & larger hamburger tap target */
    header[data-testid="stHeader"] {{
        height: 2.75rem !important;
        min-height: 2.75rem !important;
    }}

    header[data-testid="stHeader"] button,
    [data-testid="stExpandSidebarButton"],
    [data-testid="stSidebarCollapseButton"] {{
        min-width: 40px !important;
        min-height: 40px !important;
    }}

    /* Native slide-over drawer stays readable & tappable on mobile */
    section[data-testid="stSidebar"][aria-expanded="true"] {{
        border-right: 1px solid var(--color-border) !important;
        max-width: 84vw !important;
        z-index: 999999 !important;
    }}

    section[data-testid="stSidebar"] .stButton > button {{
        min-height: 44px !important;
        padding: 0.62rem var(--sidebar-inset-x) !important;
    }}

    .block-container,
    div[data-testid="stMainBlockContainer"] {{
        padding-top: 3.05rem !important;
        padding-left: 0.9rem !important;
        padding-right: 0.9rem !important;
        padding-bottom: 1.8rem !important;
    }}

    .stApp .block-container > div[data-testid="stVerticalBlock"],
    .stApp div[data-testid="stMainBlockContainer"] > div[data-testid="stVerticalBlock"] {{
        gap: 0.56rem;
    }}

    /* Compact mobile brand header (~56px tall) */
    .stApp .pm-brand-header {{
        min-height: 0;
        gap: 0.65rem;
        padding: 0.42rem 0.08rem 0.48rem 0.08rem;
    }}

    .stApp .pm-brand-header-logo {{
        height: 34px;
        max-width: 90px;
    }}

    .stApp .pm-brand-header-divider {{
        height: 22px;
    }}

    .stApp .pm-brand-header-copy {{
        flex-direction: column;
        gap: 0.06rem;
    }}

    .stApp .pm-brand-header-name {{
        font-size: 1.1rem;
        line-height: 1.12;
    }}

    .stApp .pm-brand-header-tagline {{
        font-size: 0.72rem;
        line-height: 1.18;
    }}

    /* Show reliable mobile-only navigation selector directly below brand header */
    .st-key-pm_mobile_nav_box {{
        display: block !important;
        background-color: var(--color-light);
        border: 1px solid var(--color-border);
        border-radius: var(--radius);
        padding: 0.5rem 0.65rem 0.55rem 0.65rem !important;
        margin: 0 !important;
        width: 100% !important;
    }}

    .st-key-pm_mobile_nav_box div[data-testid="stVerticalBlock"] {{
        gap: 0.25rem !important;
    }}

    .st-key-pm_mobile_nav_box [data-baseweb="select"] > div {{
        min-height: 44px !important;
        border-color: var(--color-border-strong) !important;
        background-color: var(--color-white) !important;
        font-size: 0.9rem !important;
        font-weight: 600 !important;
    }}

    /* Stack multi-column grids vertically (KPIs, filters, charts, Player Comparison) */
    .stApp div[data-testid="stMainBlockContainer"] div[data-testid="stHorizontalBlock"] {{
        flex-direction: column !important;
        gap: 0.65rem !important;
    }}

    .stApp div[data-testid="stMainBlockContainer"] div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"] {{
        flex: 1 1 100% !important;
        width: 100% !important;
        min-width: 0 !important;
        max-width: 100% !important;
    }}

    /* Touch-friendly full-width inputs & buttons */
    .stApp .block-container .stSelectbox [data-baseweb="select"] > div,
    .stApp .block-container .stMultiSelect [data-baseweb="select"] > div,
    .stApp .block-container .stTextInput input,
    .stApp .block-container .stButton > button {{
        min-height: 42px !important;
    }}

    .stApp .pm-topbar {{
        padding: 0.46rem 0.75rem;
        gap: 0.35rem;
    }}

    .stApp .pm-topbar-crumb,
    .stApp .pm-topbar-meta {{
        width: 100%;
        justify-content: flex-start;
        font-size: 0.76rem;
    }}

    .stApp .fppa-page-header {{
        padding: 0.78rem 0.95rem;
        margin-bottom: 0.25rem;
    }}

    .stApp [data-testid="stMarkdownContainer"] .fppa-page-header h1.fppa-page-title,
    .stApp .fppa-page-header h1.fppa-page-title {{
        font-size: 1.32rem !important;
    }}

    .stApp [data-testid="stMarkdownContainer"] .fppa-page-header p.fppa-page-subtitle,
    .stApp .fppa-page-header p.fppa-page-subtitle {{
        font-size: 0.83rem !important;
        margin-top: 0.35rem !important;
    }}

    .stApp .fppa-kpi-card {{
        min-height: auto;
        padding: 0.85rem 0.95rem;
    }}

    .stApp .fppa-kpi-value {{
        font-size: 1.44rem;
    }}

    .stApp .fppa-profile-card {{
        flex-direction: column;
        align-items: flex-start;
        padding: 0.95rem 1rem;
        gap: 0.75rem;
    }}

    .stApp .fppa-profile-stats {{
        width: 100%;
        gap: 0.85rem 1.25rem;
        justify-content: flex-start;
        padding-top: 0.55rem;
        border-top: 1px solid var(--color-border);
    }}

    .stApp .fppa-profile-stat {{
        align-items: flex-start;
    }}

    .stApp .fppa-chart-frame-head {{
        flex-wrap: wrap;
        gap: 0.25rem;
        padding: 0.48rem 0.68rem;
    }}

    .stApp .fppa-table th,
    .stApp .fppa-table td {{
        padding: 0.5rem 0.62rem;
    }}

    .stApp .fppa-player-cell {{
        min-width: 145px;
    }}

    .stApp .fppa-section-heading {{
        margin-top: 1.35rem;
        margin-bottom: 0.75rem;
    }}
}}

@media (max-width: 480px) {{
    .block-container,
    div[data-testid="stMainBlockContainer"] {{
        padding-left: 0.65rem !important;
        padding-right: 0.65rem !important;
    }}

    .stApp .pm-brand-header-logo {{
        height: 30px;
        max-width: 82px;
    }}

    .stApp .pm-brand-header-name {{
        font-size: 1.04rem;
    }}

    .stApp .pm-brand-header-tagline {{
        font-size: 0.7rem;
    }}

    .stApp .fppa-footer {{
        flex-direction: column;
        align-items: flex-start;
        gap: 0.25rem;
    }}
}}
</style>
"""
    st.markdown(css, unsafe_allow_html=True)
