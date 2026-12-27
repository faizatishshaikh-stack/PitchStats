"""Reusable slim top brand header displayed consistently across all nine pages."""

from __future__ import annotations

import base64
from html import escape
from pathlib import Path

import streamlit as st

from config.settings import APP_NAME, APP_TAGLINE, BRAND_SYMBOL_PATH


@st.cache_data(show_spinner=False)
def _load_logo_data_uri(file_path: str, mtime_ns: int) -> str:
    _ = mtime_ns
    raw = Path(file_path).read_bytes()
    b64 = base64.b64encode(raw).decode("ascii")
    return f"data:image/png;base64,{b64}"


def render_brand_header() -> None:
    """Render compact horizontal PitchStats header (~68–76px tall on desktop)."""
    if BRAND_SYMBOL_PATH.exists():
        src = _load_logo_data_uri(
            str(BRAND_SYMBOL_PATH),
            BRAND_SYMBOL_PATH.stat().st_mtime_ns,
        )
        logo_html = (
            f'<img class="pm-brand-header-logo" src="{src}" '
            f'alt="{escape(APP_NAME)} official logo" />'
        )
    else:
        logo_html = ""

    html = (
        '<div class="pm-brand-header">'
        f"{logo_html}"
        '<div class="pm-brand-header-divider"></div>'
        '<div class="pm-brand-header-copy">'
        f'<span class="pm-brand-header-name">{escape(APP_NAME)}</span>'
        f'<span class="pm-brand-header-tagline">{escape(APP_TAGLINE)}</span>'
        "</div>"
        "</div>"
    )
    st.markdown(html, unsafe_allow_html=True)
