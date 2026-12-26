"""Reusable empty-state panels for modules awaiting real datasets or API feeds."""

from __future__ import annotations

from html import escape

import streamlit as st


def render_empty_state(
    title: str,
    message: str,
    eyebrow: str = "No Data Connected",
    hint: str = "",
) -> None:
    """Display a structured, non-fabricated empty state explaining what will appear here."""
    hint_html = (
        f'<div class="fppa-empty-meta">{escape(hint)}</div>' if hint else ""
    )
    html = (
        '<div class="fppa-empty-state">'
        f'<div class="fppa-empty-eyebrow">{escape(eyebrow)}</div>'
        f'<div class="fppa-empty-title">{escape(title)}</div>'
        f'<p class="fppa-empty-message">{escape(message)}</p>'
        f"{hint_html}"
        "</div>"
    )
    st.markdown(html, unsafe_allow_html=True)


def render_disabled_filter_bar(fields: list[tuple[str, str]]) -> None:
    """Render a tidy row of disabled filter controls showing planned filter dimensions."""
    st.markdown(
        '<div class="fppa-filter-note">Filter controls will activate automatically once a '
        "player, team, or match dataset is loaded.</div>",
        unsafe_allow_html=True,
    )
    cols = st.columns(len(fields), gap="medium")
    for col, (label, placeholder) in zip(cols, fields):
        with col:
            st.selectbox(
                label=label,
                options=[placeholder],
                index=0,
                disabled=True,
                key=f"disabled_filter_{label}_{placeholder}",
            )
