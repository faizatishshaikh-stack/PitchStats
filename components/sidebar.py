"""Sidebar navigation — streamlined without duplicating the top brand header."""

from __future__ import annotations

from html import escape

import streamlit as st

from config.navigation import DEFAULT_PAGE_KEY, NAV_ITEMS
from services.data_service import DataSourceStatus


def render_sidebar(status: DataSourceStatus) -> str:
    """Render grouped icon navigation and return the active page key."""
    _ = status
    if "active_page" not in st.session_state:
        st.session_state["active_page"] = DEFAULT_PAGE_KEY

    active_key: str = st.session_state["active_page"]

    with st.sidebar:
        st.markdown(
            '<div class="pm-sidebar-heading">Menu</div>',
            unsafe_allow_html=True,
        )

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

    return st.session_state["active_page"]
