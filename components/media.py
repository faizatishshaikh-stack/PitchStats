"""Reusable club emblem, player portrait, and entity profile UI components.

Used on the Overview Dashboard and prepared for reuse across Player Analytics,
Team Analytics, Player Comparison, League Insights, Rankings, and Match Analysis.
"""

from __future__ import annotations

from html import escape
from typing import Sequence

import streamlit as st

from services.media_cache import (
    get_player_photo_src_and_fallback,
    get_team_logo_src_and_fallback,
)


def team_logo_img_html(
    team_id: int | None,
    team_name: str | None = None,
    size: int = 20,
) -> str:
    """Return an inline HTML ``<img>`` tag for a cached club emblem (CDN + SVG fallback)."""
    src, fallback = get_team_logo_src_and_fallback(team_id, team_name)
    alt = escape(str(team_name or "Club emblem"))
    px = int(size)
    onerror = (
        f' onerror="this.onerror=null;this.src=\'{fallback}\';"'
        if fallback
        else ""
    )
    return (
        f'<img class="fppa-team-logo" src="{src}" alt="{alt}" '
        f'width="{px}" height="{px}" style="width:{px}px;height:{px}px;"{onerror} />'
    )


def player_photo_img_html(
    player_id: int | None,
    player_name: str | None = None,
    size: int = 34,
) -> str:
    """Return an inline HTML circular ``<img>`` tag for a player portrait (CDN + SVG fallback)."""
    src, fallback = get_player_photo_src_and_fallback(player_id, player_name)
    alt = escape(str(player_name or "Player photo"))
    px = int(size)
    onerror = (
        f' onerror="this.onerror=null;this.src=\'{fallback}\';"'
        if fallback
        else ""
    )
    return (
        f'<img class="fppa-player-photo" src="{src}" alt="{alt}" '
        f'width="{px}" height="{px}" style="width:{px}px;height:{px}px;"{onerror} />'
    )


def render_team_cell_html(
    team_name: str,
    team_id: int | None,
    size: int = 22,
    bold: bool = True,
) -> str:
    """Return ``__RAW__`` table cell HTML showing club emblem aligned beside club name."""
    img = team_logo_img_html(team_id, team_name, size=size)
    cls = "fppa-entity-name fppa-entity-name--bold" if bold else "fppa-entity-name"
    return (
        '__RAW__<div class="fppa-team-cell">'
        f"{img}"
        f'<span class="{cls}">{escape(team_name)}</span>'
        "</div>"
    )


def render_player_cell_html(
    player_name: str,
    player_id: int | None,
    team_name: str | None = None,
    team_id: int | None = None,
    photo_size: int = 34,
) -> str:
    """Return ``__RAW__`` table cell HTML with player portrait, name, and club line."""
    portrait = player_photo_img_html(player_id, player_name, size=photo_size)
    club_html = ""
    if team_name:
        crest = team_logo_img_html(team_id, team_name, size=13)
        club_html = (
            '<div class="fppa-player-club">'
            f"{crest}<span>{escape(team_name)}</span>"
            "</div>"
        )
    return (
        '__RAW__<div class="fppa-player-cell">'
        f"{portrait}"
        '<div class="fppa-player-meta">'
        f'<div class="fppa-entity-name fppa-entity-name--bold">{escape(player_name)}</div>'
        f"{club_html}"
        "</div>"
        "</div>"
    )


def render_rank_badge_html(rank: int | None, highlight_top: int = 4) -> str:
    """Return ``__RAW__`` table cell HTML with a subtle green rank chip for top spots."""
    if rank is None:
        return "—"
    if rank <= highlight_top:
        return f'__RAW__<span class="fppa-rank-chip fppa-rank-chip--top">{int(rank)}</span>'
    return f'__RAW__<span class="fppa-rank-chip">{int(rank)}</span>'


def render_form_pills_html(form_str: str | None) -> str:
    """Return ``__RAW__`` table cell HTML for W/D/L form sequence in strict green palette."""
    if not form_str:
        return "—"
    pills: list[str] = []
    for ch in str(form_str).strip().upper():
        if ch == "W":
            pills.append('<span class="fppa-form-pill fppa-form-pill--w">W</span>')
        elif ch == "D":
            pills.append('<span class="fppa-form-pill fppa-form-pill--d">D</span>')
        elif ch == "L":
            pills.append('<span class="fppa-form-pill fppa-form-pill--l">L</span>')
    if not pills:
        return "—"
    return f'__RAW__<div class="fppa-form-strip">{"".join(pills)}</div>'


def render_highlight_card(
    label: str,
    value: str,
    detail: str,
    media_html: str = "",
    tinted: bool = False,
) -> None:
    """Render a compact polished highlight card with optional club emblem or player portrait."""
    card_cls = "fppa-highlight-card fppa-highlight-card--tinted" if tinted else "fppa-highlight-card"
    media_wrap = f'<div class="fppa-highlight-media">{media_html}</div>' if media_html else ""
    html = (
        f'<div class="{card_cls}">'
        '<div class="fppa-highlight-top">'
        f"{media_wrap}"
        '<div class="fppa-highlight-text">'
        f'<div class="fppa-highlight-label">{escape(label)}</div>'
        f'<div class="fppa-highlight-value">{escape(value)}</div>'
        "</div>"
        "</div>"
        f'<div class="fppa-highlight-detail">{escape(detail)}</div>'
        "</div>"
    )
    st.markdown(html, unsafe_allow_html=True)


def render_entity_profile_card(
    title: str,
    subtitle: str,
    stats: Sequence[tuple[str, str]] | None = None,
    player_id: int | None = None,
    team_id: int | None = None,
    team_name: str | None = None,
) -> None:
    """Reusable profile header card for future Player Analytics & Player Comparison pages."""
    if player_id is not None:
        avatar = player_photo_img_html(player_id, title, size=62)
    else:
        avatar = team_logo_img_html(team_id, team_name or title, size=54)

    club_line = ""
    if player_id is not None and team_name:
        club_line = (
            '<div class="fppa-profile-club">'
            f"{team_logo_img_html(team_id, team_name, size=16)}"
            f"<span>{escape(team_name)}</span>"
            "</div>"
        )

    stats_html = ""
    if stats:
        items = "".join(
            f'<div class="fppa-profile-stat"><span class="fppa-profile-stat-val">{escape(val)}</span>'
            f'<span class="fppa-profile-stat-lbl">{escape(lbl)}</span></div>'
            for lbl, val in stats
        )
        stats_html = f'<div class="fppa-profile-stats">{items}</div>'

    html = (
        '<div class="fppa-profile-card">'
        f'<div class="fppa-profile-avatar">{avatar}</div>'
        '<div class="fppa-profile-main">'
        f'<div class="fppa-profile-title">{escape(title)}</div>'
        f"{club_line}"
        f'<div class="fppa-profile-subtitle">{escape(subtitle)}</div>'
        "</div>"
        f"{stats_html}"
        "</div>"
    )
    st.markdown(html, unsafe_allow_html=True)
