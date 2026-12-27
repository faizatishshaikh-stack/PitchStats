"""Page layout helpers: headers, section headings, clean tables, and footer."""

from __future__ import annotations

from html import escape
from typing import Sequence

import streamlit as st

from config.settings import APP_NAME, APP_SUBTITLE, APP_TAGLINE


def render_page_header(
    title: str,
    subtitle: str,
    section_group: str,
    status_label: str | None = None,
    status_active: bool = False,
) -> None:
    """Render a consistent editorial page header with subtle light-green accent surface."""
    badge_html = ""
    if status_label:
        badge_class = "fppa-badge" if status_active else "fppa-badge fppa-badge--neutral"
        badge_html = f'<span class="{badge_class}">{escape(status_label)}</span>'
    html = (
        '<div class="fppa-page-header">'
        '<div class="fppa-page-header-row">'
        '<div>'
        f'<div class="fppa-breadcrumb">{escape(section_group)}</div>'
        f'<h1 class="fppa-page-title">{escape(title)}</h1>'
        f'<p class="fppa-page-subtitle">{escape(subtitle)}</p>'
        '</div>'
        f"{badge_html}"
        "</div>"
        "</div>"
    )
    st.markdown(html, unsafe_allow_html=True)


def render_section_heading(title: str, meta: str = "") -> None:
    """Render a crisp hairline-underlined section heading."""
    meta_html = (
        f'<span class="fppa-section-meta">{escape(meta)}</span>' if meta else ""
    )
    html = (
        '<div class="fppa-section-heading">'
        f'<h2 class="fppa-section-title">{escape(title)}</h2>'
        f"{meta_html}"
        "</div>"
    )
    st.markdown(html, unsafe_allow_html=True)


def render_clean_table(
    headers: Sequence[str],
    rows: Sequence[Sequence[str]],
    alignments: Sequence[str] | None = None,
    row_classes: Sequence[str] | None = None,
) -> None:
    """Render a lightweight, styled HTML table for metadata, schemas, and stats.

    Cell values are escaped unless they start with ``__RAW__`` (used sparingly
    only for trusted internal markup such as club emblems, player portraits, or
    colour swatches). Optional ``alignments`` accepts ``"left"``, ``"center"``,
    or ``"right"`` per column. Optional ``row_classes`` attaches CSS classes per
    body row (e.g. subtle top-four or relegation indicators).
    """
    def _align_cls(idx: int) -> str:
        if not alignments or idx >= len(alignments):
            return ""
        val = alignments[idx]
        if val == "right":
            return ' class="fppa-col-right"'
        if val == "center":
            return ' class="fppa-col-center"'
        return ""

    thead = "".join(
        f"<th{_align_cls(i)}>{escape(h)}</th>" for i, h in enumerate(headers)
    )
    body_rows: list[str] = []
    for row_idx, row in enumerate(rows):
        cells = []
        for i, cell in enumerate(row):
            if cell.startswith("__RAW__"):
                cells.append(f"<td{_align_cls(i)}>{cell[7:]}</td>")
            else:
                cells.append(f"<td{_align_cls(i)}>{escape(cell)}</td>")
        r_cls = (
            f' class="{escape(row_classes[row_idx])}"'
            if row_classes and row_idx < len(row_classes) and row_classes[row_idx]
            else ""
        )
        body_rows.append(f"<tr{r_cls}>{''.join(cells)}</tr>")

    html = (
        '<div class="fppa-table-wrap">'
        f'<table class="fppa-table"><thead><tr>{thead}</tr></thead>'
        f'<tbody>{"".join(body_rows)}</tbody></table>'
        "</div>"
    )
    st.markdown(html, unsafe_allow_html=True)


def render_vertical_spacer(size: str = "sm") -> None:
    """Insert a subtle consistent vertical gap."""
    cls = "fppa-spacer-md" if size == "md" else "fppa-spacer-sm"
    st.markdown(f'<div class="{cls}"></div>', unsafe_allow_html=True)


def render_notice_banner(label: str, body: str) -> None:
    """Render a compact reusable notice banner for data-scope or integrity notes."""
    html = (
        '<div class="pm-notice-banner">'
        f'<strong>{escape(label)}:</strong> {escape(body)}'
        "</div>"
    )
    st.markdown(html, unsafe_allow_html=True)


def render_footer() -> None:
    """Render a minimal institutional footer at the bottom of each page."""
    html = (
        '<div class="fppa-footer">'
        f'<span><strong>{escape(APP_NAME)}</strong> &middot; {escape(APP_SUBTITLE)}</span>'
        f"<span>{escape(APP_TAGLINE)}</span>"
        "</div>"
    )
    st.markdown(html, unsafe_allow_html=True)
