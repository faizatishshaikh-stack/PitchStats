"""Branded sidebar with football emblem, icon navigation, and refined data status panel."""

from __future__ import annotations

from html import escape

import streamlit as st

from config.navigation import DEFAULT_PAGE_KEY, NAV_ITEMS
from config.settings import APP_SHORT_NAME, APP_VERSION
from data_processing.storage import load_metadata
from services.data_service import DataSourceStatus

# Clean minimal monochrome football crest/pitch SVG rendered on primary green badge.
_BRAND_MARK_SVG = (
    '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" '
    'xmlns="http://www.w3.org/2000/svg" aria-hidden="true">'
    '<circle cx="12" cy="12" r="9.2" stroke="#FFFFFF" stroke-width="1.65"/>'
    '<polygon points="12,7.3 15.9,10.1 14.4,14.7 9.6,14.7 8.1,10.1" '
    'stroke="#FFFFFF" stroke-width="1.4" stroke-linejoin="round" fill="none"/>'
    '<line x1="12" y1="2.8" x2="12" y2="7.3" stroke="#FFFFFF" stroke-width="1.35"/>'
    '<line x1="20.7" y1="8.7" x2="15.9" y2="10.1" stroke="#FFFFFF" stroke-width="1.35"/>'
    '<line x1="17.4" y1="19.4" x2="14.4" y2="14.7" stroke="#FFFFFF" stroke-width="1.35"/>'
    '<line x1="6.6" y1="19.4" x2="9.6" y2="14.7" stroke="#FFFFFF" stroke-width="1.35"/>'
    '<line x1="3.3" y1="8.7" x2="8.1" y2="10.1" stroke="#FFFFFF" stroke-width="1.35"/>'
    "</svg>"
)


def _render_brand_header() -> None:
    html = (
        '<div class="fppa-brand">'
        f'<div class="fppa-brand-mark">{_BRAND_MARK_SVG}</div>'
        '<div class="fppa-brand-text">'
        f'<span class="fppa-brand-title">{escape(APP_SHORT_NAME)}</span>'
        '<span class="fppa-brand-subtitle">Football Performance Platform</span>'
        "</div>"
        "</div>"
    )
    st.markdown(html, unsafe_allow_html=True)


def _status_row(label: str, value: str, active: bool) -> str:
    dot_cls = "fppa-status-dot fppa-status-dot--active" if active else "fppa-status-dot"
    val_cls = "fppa-status-val fppa-status-val--active" if active else "fppa-status-val"
    return (
        '<div class="fppa-status-row">'
        f'<span class="fppa-status-key"><span class="{dot_cls}"></span>{escape(label)}</span>'
        f'<span class="{val_cls}">{escape(value)}</span>'
        "</div>"
    )


def _render_data_status_box(status: DataSourceStatus) -> None:
    api_cfg = status.api_settings
    meta = load_metadata(
        league_id=api_cfg.default_league_id,
        season=api_cfg.default_season,
    )
    has_snapshot = meta is not None
    raw_count = len(status.local_files)

    api_text = "Configured" if status.api_configured else "Not set"
    if has_snapshot:
        dataset_text = "Snapshot ready"
        dataset_active = True
    elif raw_count > 0:
        dataset_text = f"{raw_count} raw file{'s' if raw_count != 1 else ''}"
        dataset_active = True
    else:
        dataset_text = "None loaded"
        dataset_active = False

    html = (
        '<div class="fppa-sidebar-status">'
        '<div class="fppa-sidebar-status-title">Data Sources</div>'
        + _status_row("External API", api_text, status.api_configured)
        + _status_row("Local Data", dataset_text, dataset_active)
        + _status_row("Cache Layer", "Ready", True)
        + "</div>"
        f'<div class="fppa-sidebar-foot">Version {escape(APP_VERSION)}</div>'
    )
    st.markdown(html, unsafe_allow_html=True)


def render_sidebar(status: DataSourceStatus) -> str:
    """Render sidebar navigation with consistent line icons and return active page key."""
    if "active_page" not in st.session_state:
        st.session_state["active_page"] = DEFAULT_PAGE_KEY

    active_key: str = st.session_state["active_page"]

    with st.sidebar:
        _render_brand_header()

        current_group: str | None = None
        for item in NAV_ITEMS:
            if item.group != current_group:
                group_cls = (
                    "fppa-nav-group fppa-nav-group--first"
                    if current_group is None
                    else "fppa-nav-group"
                )
                current_group = item.group
                st.markdown(
                    f'<div class="{group_cls}">{escape(current_group)}</div>',
                    unsafe_allow_html=True,
                )

            is_active = item.key == active_key
            if st.button(
                label=item.label,
                key=f"nav_{item.key}",
                icon=item.icon,
                type="primary" if is_active else "secondary",
                use_container_width=True,
            ):
                if active_key != item.key:
                    st.session_state["active_page"] = item.key
                    st.rerun()

        _render_data_status_box(status)

    return st.session_state["active_page"]
