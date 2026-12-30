"""Local media caching for API-Football team emblems and player photographs.

Images are fetched exclusively from API-Football's public media CDN:
- Teams:   https://media.api-sports.io/football/teams/{TEAM_ID}.png
- Players: https://media.api-sports.io/football/players/{PLAYER_ID}.png

Media requests do NOT send an API key and do NOT consume the daily data quota.
All images are cached locally under ``data/media/`` (gitignored) and served as
base64 data URIs so inline HTML tables and Plotly charts render instantaneously
and offline across Streamlit reruns.
"""

from __future__ import annotations

import base64
from dataclasses import dataclass
from html import escape
from pathlib import Path
from typing import Iterable

import requests
import streamlit as st

from config.settings import DATA_DIR
from config.theme import PALETTE

MEDIA_DIR = DATA_DIR / "media"
TEAM_MEDIA_DIR = MEDIA_DIR / "teams"
PLAYER_MEDIA_DIR = MEDIA_DIR / "players"

TEAM_LOGO_URL_TEMPLATE = "https://media.api-sports.io/football/teams/{team_id}.png"
PLAYER_PHOTO_URL_TEMPLATE = "https://media.api-sports.io/football/players/{player_id}.png"

CDN_TIMEOUT_SECONDS = 12


@dataclass(frozen=True)
class MediaBatchResult:
    """Summary of a batch media download operation."""

    downloaded: int
    already_cached: int
    failed: int
    failed_ids: tuple[int, ...] = ()


def get_team_logo_url(team_id: int) -> str:
    return TEAM_LOGO_URL_TEMPLATE.format(team_id=int(team_id))


def get_player_photo_url(player_id: int) -> str:
    return PLAYER_PHOTO_URL_TEMPLATE.format(player_id=int(player_id))


def get_team_logo_path(team_id: int | None) -> Path | None:
    """Return local cached PNG path for a team emblem if valid, else ``None``."""
    if team_id is None:
        return None
    try:
        tid = int(team_id)
    except (TypeError, ValueError):
        return None
    path = TEAM_MEDIA_DIR / f"{tid}.png"
    return path if path.exists() and path.stat().st_size > 0 else None


def get_player_photo_path(player_id: int | None) -> Path | None:
    """Return local cached PNG path for a player portrait if valid, else ``None``."""
    if player_id is None:
        return None
    try:
        pid = int(player_id)
    except (TypeError, ValueError):
        return None
    path = PLAYER_MEDIA_DIR / f"{pid}.png"
    return path if path.exists() and path.stat().st_size > 0 else None


def _download_image(session: requests.Session, url: str, target_path: Path) -> bool:
    """Download a single image from the CDN and validate it is a non-empty image."""
    try:
        resp = session.get(url, timeout=CDN_TIMEOUT_SECONDS)
        if resp.status_code != 200:
            return False
        content_type = resp.headers.get("Content-Type", "").lower()
        if not content_type.startswith("image/") or not resp.content:
            return False
        target_path.parent.mkdir(parents=True, exist_ok=True)
        target_path.write_bytes(resp.content)
        return True
    except requests.RequestException:
        return False


def download_team_logos(team_ids: Iterable[int], force: bool = False) -> MediaBatchResult:
    """Download and cache missing club emblems locally."""
    TEAM_MEDIA_DIR.mkdir(parents=True, exist_ok=True)
    session = requests.Session()
    session.headers.update({"User-Agent": "PitchStats-Media/0.3"})

    downloaded = 0
    cached = 0
    failed_ids: list[int] = []

    for raw_id in sorted({int(tid) for tid in team_ids if tid is not None}):
        target = TEAM_MEDIA_DIR / f"{raw_id}.png"
        if not force and target.exists() and target.stat().st_size > 0:
            cached += 1
            continue
        if _download_image(session, get_team_logo_url(raw_id), target):
            downloaded += 1
        else:
            failed_ids.append(raw_id)

    return MediaBatchResult(
        downloaded=downloaded,
        already_cached=cached,
        failed=len(failed_ids),
        failed_ids=tuple(failed_ids),
    )


def download_player_photos(player_ids: Iterable[int], force: bool = False) -> MediaBatchResult:
    """Download and cache missing player portraits locally."""
    PLAYER_MEDIA_DIR.mkdir(parents=True, exist_ok=True)
    session = requests.Session()
    session.headers.update({"User-Agent": "PitchStats-Media/0.3"})

    downloaded = 0
    cached = 0
    failed_ids: list[int] = []

    for raw_id in sorted({int(pid) for pid in player_ids if pid is not None}):
        target = PLAYER_MEDIA_DIR / f"{raw_id}.png"
        if not force and target.exists() and target.stat().st_size > 0:
            cached += 1
            continue
        if _download_image(session, get_player_photo_url(raw_id), target):
            downloaded += 1
        else:
            failed_ids.append(raw_id)

    return MediaBatchResult(
        downloaded=downloaded,
        already_cached=cached,
        failed=len(failed_ids),
        failed_ids=tuple(failed_ids),
    )


@st.cache_data(show_spinner=False)
def _encode_file_data_uri(file_path: str, mtime_ns: int) -> str:
    _ = mtime_ns
    raw = Path(file_path).read_bytes()
    b64 = base64.b64encode(raw).decode("ascii")
    return f"data:image/png;base64,{b64}"


def _initials(name: str | None) -> str:
    if not name:
        return "?"
    parts = [p for p in str(name).replace(".", " ").split() if p]
    if not parts:
        return "?"
    if len(parts) == 1:
        return parts[0][:2].upper()
    return (parts[0][0] + parts[-1][0]).upper()


def get_team_fallback_data_uri(team_name: str | None = None) -> str:
    """Return a clean white-and-green SVG shield fallback data URI for missing crests."""
    label = escape(_initials(team_name))
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 36 36">'
        f'<path d="M18 2L5 7v10c0 8.5 5.4 14.9 13 17 7.6-2.1 13-8.5 13-17V7L18 2z" '
        f'fill="{PALETTE["light_green"]}" stroke="{PALETTE["primary_green"]}" stroke-width="2"/>'
        f'<text x="18" y="21.5" text-anchor="middle" font-family="Arial, sans-serif" '
        f'font-size="11" font-weight="700" fill="{PALETTE["primary_green"]}">{label}</text>'
        "</svg>"
    )
    b64 = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    return f"data:image/svg+xml;base64,{b64}"


def get_player_fallback_data_uri(player_name: str | None = None) -> str:
    """Return a clean white-and-green circular SVG avatar fallback for missing photos."""
    label = escape(_initials(player_name))
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 40">'
        f'<circle cx="20" cy="20" r="19" fill="{PALETTE["light_green"]}" '
        f'stroke="{PALETTE["soft_border"]}" stroke-width="1.5"/>'
        f'<text x="20" y="24.5" text-anchor="middle" font-family="Arial, sans-serif" '
        f'font-size="13" font-weight="700" fill="{PALETTE["primary_green"]}">{label}</text>'
        "</svg>"
    )
    b64 = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    return f"data:image/svg+xml;base64,{b64}"


def get_team_logo_data_uri(team_id: int | None, team_name: str | None = None) -> str:
    """Return base64 data URI for a cached team logo, or clean SVG shield fallback."""
    path = get_team_logo_path(team_id)
    if path is not None:
        return _encode_file_data_uri(str(path), path.stat().st_mtime_ns)
    return get_team_fallback_data_uri(team_name)


def get_player_photo_data_uri(player_id: int | None, player_name: str | None = None) -> str:
    """Return base64 data URI for a cached player photo, or clean SVG avatar fallback."""
    path = get_player_photo_path(player_id)
    if path is not None:
        return _encode_file_data_uri(str(path), path.stat().st_mtime_ns)
    return get_player_fallback_data_uri(player_name)


def get_team_logo_src_and_fallback(
    team_id: int | None,
    team_name: str | None = None,
) -> tuple[str, str | None]:
    """Return ``(primary_src, onerror_fallback_src)`` for a club emblem.

    Prefers locally cached PNGs (instant/offline). When absent, falls back to the
    public API-Football CDN URL (zero API quota) with an inline SVG monogram backup.
    """
    path = get_team_logo_path(team_id)
    if path is not None:
        return _encode_file_data_uri(str(path), path.stat().st_mtime_ns), None
    svg_fallback = get_team_fallback_data_uri(team_name)
    if team_id is not None:
        try:
            return get_team_logo_url(int(team_id)), svg_fallback
        except (TypeError, ValueError):
            pass
    return svg_fallback, None


def get_player_photo_src_and_fallback(
    player_id: int | None,
    player_name: str | None = None,
) -> tuple[str, str | None]:
    """Return ``(primary_src, onerror_fallback_src)`` for a player portrait.

    Prefers locally cached PNGs (instant/offline). When absent, falls back to the
    public API-Football CDN URL (zero API quota) with an inline SVG avatar backup.
    """
    path = get_player_photo_path(player_id)
    if path is not None:
        return _encode_file_data_uri(str(path), path.stat().st_mtime_ns), None
    svg_fallback = get_player_fallback_data_uri(player_name)
    if player_id is not None:
        try:
            return get_player_photo_url(int(player_id)), svg_fallback
        except (TypeError, ValueError):
            pass
    return svg_fallback, None
