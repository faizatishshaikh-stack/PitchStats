"""Central application settings and secure secret resolution."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
BRAND_ASSETS_DIR = BASE_DIR / "assets" / "brand"
BRAND_LOGO_FULL_PATH = BRAND_ASSETS_DIR / "pitchstats_logo_original.jpg"
BRAND_SYMBOL_PATH = BRAND_ASSETS_DIR / "pitchstats_symbol.png"
BRAND_FAVICON_PATH = BRAND_ASSETS_DIR / "pitchstats_favicon.png"

SUPPORTED_FILE_EXTENSIONS = (".csv", ".xlsx", ".xls")

# Load local .env file if present; never overrides already-set environment variables.
load_dotenv(BASE_DIR / ".env", override=False)

APP_NAME = "PitchStats"
APP_SHORT_NAME = "PitchStats"
APP_SUBTITLE = "Football Performance & Team Analytics"
APP_TAGLINE = "See the game beyond the score."
APP_VERSION = "0.3.0"

# API-Football v3 defaults
API_FOOTBALL_DIRECT_BASE_URL = "https://v3.football.api-sports.io"
API_FOOTBALL_RAPIDAPI_BASE_URL = "https://api-football-v1.p.rapidapi.com/v3"
API_FOOTBALL_RAPIDAPI_HOST = "api-football-v1.p.rapidapi.com"

# Competition defaults (English Premier League in API-Football v3)
PREMIER_LEAGUE_ID = 39
PREMIER_LEAGUE_NAME = "Premier League"
DEFAULT_FOOTBALL_SEASON = 2024


def _read_streamlit_secret(key: str) -> str | None:
    """Safely look up a key from Streamlit secrets without failing if missing."""
    try:
        import streamlit as st

        if key in st.secrets:
            value = st.secrets[key]
            return str(value).strip() if value is not None else None
    except Exception:
        # Outside a running Streamlit context or when secrets.toml does not exist.
        return None
    return None


def get_secret(key: str, default: str = "") -> str:
    """Resolve a configuration value from Streamlit secrets first, then environment variables."""
    secret_val = _read_streamlit_secret(key)
    if secret_val:
        return secret_val
    env_val = os.getenv(key, "").strip()
    if env_val:
        return env_val
    return default


def _get_int_setting(key: str, default: int) -> int:
    raw = get_secret(key, "")
    if not raw:
        return default
    try:
        value = int(raw)
        return value if value > 0 else default
    except ValueError:
        return default


def _resolve_default_base_url(provider: str, explicit_url: str) -> str:
    if explicit_url:
        return explicit_url.rstrip("/")
    normalized = provider.lower()
    if normalized == "api-football":
        return API_FOOTBALL_DIRECT_BASE_URL
    if normalized == "rapidapi":
        return API_FOOTBALL_RAPIDAPI_BASE_URL
    return ""


def _resolve_default_host(provider: str, explicit_host: str) -> str:
    if explicit_host:
        return explicit_host
    if provider.lower() == "rapidapi":
        return API_FOOTBALL_RAPIDAPI_HOST
    return ""


@dataclass(frozen=True)
class APISettings:
    """Configuration snapshot for external football API communication."""

    provider: str
    base_url: str
    api_key: str
    api_host: str
    default_league_id: int
    default_season: int
    timeout_seconds: int
    cache_ttl_seconds: int

    @property
    def is_key_present(self) -> bool:
        return bool(self.api_key)

    @property
    def is_base_url_present(self) -> bool:
        return bool(self.base_url)

    @property
    def is_configured(self) -> bool:
        """True only when both a base URL and an API key are supplied."""
        return self.is_key_present and self.is_base_url_present


def load_api_settings() -> APISettings:
    """Build current API settings from Streamlit secrets or environment variables."""
    provider = get_secret("FOOTBALL_API_PROVIDER", "api-football").lower()
    explicit_url = get_secret("FOOTBALL_API_BASE_URL", "")
    explicit_host = get_secret("FOOTBALL_API_HOST", "")

    return APISettings(
        provider=provider,
        base_url=_resolve_default_base_url(provider, explicit_url),
        api_key=get_secret("FOOTBALL_API_KEY", ""),
        api_host=_resolve_default_host(provider, explicit_host),
        default_league_id=_get_int_setting("FOOTBALL_DEFAULT_LEAGUE_ID", PREMIER_LEAGUE_ID),
        default_season=_get_int_setting("FOOTBALL_DEFAULT_SEASON", DEFAULT_FOOTBALL_SEASON),
        timeout_seconds=_get_int_setting("API_TIMEOUT_SECONDS", 15),
        cache_ttl_seconds=_get_int_setting("API_CACHE_TTL_SECONDS", 900),
    )


def get_dataset_cache_ttl() -> int:
    """Return cache TTL (seconds) for CSV/Excel dataset loads."""
    return _get_int_setting("DATASET_CACHE_TTL_SECONDS", 300)
