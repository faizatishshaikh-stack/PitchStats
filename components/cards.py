"""Reusable card components for KPI placeholders, module summaries, and rows."""

from __future__ import annotations

from html import escape
from typing import Sequence

import streamlit as st


def render_kpi_card(
    label: str,
    value: str | None = None,
    caption: str = "Awaiting dataset",
) -> None:
    """Render one KPI card showing a dash placeholder when no real value exists."""
    display_value = value if value is not None else "—"
    value_cls = (
        "fppa-kpi-value" if value is not None else "fppa-kpi-value fppa-kpi-value--empty"
    )
    html = (
        '<div class="fppa-kpi-card">'
        f'<div class="fppa-kpi-label">{escape(label)}</div>'
        f'<div class="{value_cls}">{escape(display_value)}</div>'
        f'<div class="fppa-kpi-caption">{escape(caption)}</div>'
        "</div>"
    )
    st.markdown(html, unsafe_allow_html=True)


def render_kpi_row(items: Sequence[tuple[str, str | None, str]]) -> None:
    """Render an evenly spaced horizontal row of KPI cards."""
    cols = st.columns(len(items), gap="medium")
    for col, (label, value, caption) in zip(cols, items):
        with col:
            render_kpi_card(label=label, value=value, caption=caption)


def render_info_card(
    title: str,
    body: str,
    bullets: Sequence[str] | None = None,
    tinted: bool = False,
) -> None:
    """Render a bordered informational card with optional bullet list."""
    card_cls = "fppa-card fppa-card--tinted" if tinted else "fppa-card"
    bullets_html = ""
    if bullets:
        li_items = "".join(f"<li>{escape(item)}</li>" for item in bullets)
        bullets_html = f'<ul class="fppa-card-list">{li_items}</ul>'
    html = (
        f'<div class="{card_cls}">'
        f'<div class="fppa-card-title">{escape(title)}</div>'
        f'<p class="fppa-card-body">{escape(body)}</p>'
        f"{bullets_html}"
        "</div>"
    )
    st.markdown(html, unsafe_allow_html=True)
