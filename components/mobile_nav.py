"""Compact mobile-only navigation selector synced with the desktop sidebar.

Hidden on desktop and tablet landscape (>768px) via ``.st-key-pm_mobile_nav_box``
so desktop visuals remain unchanged while phone and portrait-tablet users get
an instant, touch-friendly, zero-overlap selector covering all nine sections.
"""

from __future__ import annotations

import streamlit as st

from config.navigation import DEFAULT_PAGE_KEY, NAV_BY_KEY, NAV_BY_LABEL, NAV_LABELS


def _on_mobile_nav_change() -> None:
    chosen_label = st.session_state.get("mobile_nav_select")
    item = NAV_BY_LABEL.get(chosen_label) if chosen_label else None
    if item is not None:
        st.session_state["active_page"] = item.key


def render_mobile_nav(active_key: str) -> None:
    """Render a full-width mobile-only section picker synced to ``active_page``."""
    nav_item = NAV_BY_KEY.get(active_key, NAV_BY_KEY[DEFAULT_PAGE_KEY])

    # Keep selector in sync when navigation happens via the desktop sidebar.
    if st.session_state.get("mobile_nav_select") != nav_item.label:
        st.session_state["mobile_nav_select"] = nav_item.label

    with st.container(key="pm_mobile_nav_box"):
        st.markdown(
            '<div class="pm-mobile-nav-label">Navigate Section</div>',
            unsafe_allow_html=True,
        )
        st.selectbox(
            label="Navigate section",
            options=NAV_LABELS,
            key="mobile_nav_select",
            label_visibility="collapsed",
            on_change=_on_mobile_nav_change,
        )
