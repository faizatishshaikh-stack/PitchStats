"""Reusable HTTP client using Python Requests for external football data APIs.

API credentials are read exclusively via ``config.settings.load_api_settings()``
(Streamlit secrets or environment variables) and are never logged or returned.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import requests
import streamlit as st

from config.settings import APISettings, load_api_settings


@dataclass(frozen=True)
class RateLimitInfo:
    """Rate-limit quota metadata parsed from API response headers when available."""

    limit: int | None = None
    remaining: int | None = None


@dataclass(frozen=True)
class APIResponse:
    """Normalized outcome returned by ``FootballAPIClient.get``."""

    ok: bool
    status_code: int | None
    data: Any = None
    error: str | None = None
    rate_limit: RateLimitInfo | None = None


def _safe_int(value: str | None) -> int | None:
    if value is None:
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _extract_rate_limit(headers: Any) -> RateLimitInfo | None:
    """Read API-Sports or RapidAPI rate-limit headers if present."""
    if not headers:
        return None
    limit = _safe_int(
        headers.get("x-ratelimit-requests-limit")
        or headers.get("x-ratelimit-limit")
    )
    remaining = _safe_int(
        headers.get("x-ratelimit-requests-remaining")
        or headers.get("x-ratelimit-remaining")
    )
    if limit is None and remaining is None:
        return None
    return RateLimitInfo(limit=limit, remaining=remaining)


def _extract_api_football_error(payload: Any) -> str | None:
    """Detect API-Football v3 application-level errors returned inside HTTP 200 JSON."""
    if not isinstance(payload, dict):
        return None
    errors = payload.get("errors")
    if not errors:
        return None
    if isinstance(errors, dict):
        parts = [f"{key}: {val}" for key, val in errors.items() if val]
        return "; ".join(parts) if parts else None
    if isinstance(errors, list):
        parts = [str(item) for item in errors if item]
        return "; ".join(parts) if parts else None
    return str(errors)


class FootballAPIClient:
    """Provider-agnostic football API client built on ``requests.Session``."""

    def __init__(self, settings: APISettings | None = None) -> None:
        self.settings = settings or load_api_settings()
        self._session = requests.Session()
        self._session.headers.update(self._build_headers())

    def _build_headers(self) -> dict[str, str]:
        headers = {
            "Accept": "application/json",
            "User-Agent": "FPPA-Analytics/0.2",
        }
        if self.settings.api_key:
            provider = self.settings.provider.lower()
            if provider == "api-football":
                headers["x-apisports-key"] = self.settings.api_key
            elif provider == "rapidapi":
                headers["x-rapidapi-key"] = self.settings.api_key
            elif provider == "football-data":
                headers["X-Auth-Token"] = self.settings.api_key
            else:
                headers["Authorization"] = f"Bearer {self.settings.api_key}"
        if self.settings.api_host:
            headers["x-rapidapi-host"] = self.settings.api_host
        return headers

    @property
    def is_configured(self) -> bool:
        return self.settings.is_configured

    def get(
        self,
        endpoint: str,
        params: dict[str, Any] | None = None,
    ) -> APIResponse:
        """Perform a safe GET request against ``<base_url>/<endpoint>``."""
        if not self.is_configured:
            return APIResponse(
                ok=False,
                status_code=None,
                error=(
                    "External football API is not configured. Provide FOOTBALL_API_KEY "
                    "(and FOOTBALL_API_BASE_URL if using a custom provider) via environment "
                    "variables or .streamlit/secrets.toml."
                ),
            )

        url = f"{self.settings.base_url}/{endpoint.lstrip('/')}"
        clean_params = {k: v for k, v in (params or {}).items() if v is not None}

        try:
            response = self._session.get(
                url,
                params=clean_params or None,
                timeout=self.settings.timeout_seconds,
            )
            rate_limit = _extract_rate_limit(response.headers)

            if response.status_code in (401, 403):
                return APIResponse(
                    ok=False,
                    status_code=response.status_code,
                    error=(
                        "API authentication failed. Verify FOOTBALL_API_KEY and "
                        "FOOTBALL_API_PROVIDER match your API-Football subscription."
                    ),
                    rate_limit=rate_limit,
                )
            if response.status_code == 429:
                return APIResponse(
                    ok=False,
                    status_code=429,
                    error=(
                        "API rate limit reached. Wait before retrying or increase "
                        "API_CACHE_TTL_SECONDS."
                    ),
                    rate_limit=rate_limit,
                )
            response.raise_for_status()

            payload = response.json()
            app_error = _extract_api_football_error(payload)
            if app_error:
                return APIResponse(
                    ok=False,
                    status_code=response.status_code,
                    error=f"API error: {app_error}",
                    rate_limit=rate_limit,
                )

            return APIResponse(
                ok=True,
                status_code=response.status_code,
                data=payload,
                rate_limit=rate_limit,
            )

        except requests.Timeout:
            return APIResponse(
                ok=False,
                status_code=None,
                error=f"API request timed out after {self.settings.timeout_seconds}s.",
            )
        except requests.ConnectionError:
            return APIResponse(
                ok=False,
                status_code=None,
                error="Could not reach the football API host. Check your network connection.",
            )
        except requests.RequestException as exc:
            status = getattr(getattr(exc, "response", None), "status_code", None)
            return APIResponse(
                ok=False,
                status_code=status,
                error=f"API request failed ({status or 'network error'}).",
            )
        except ValueError:
            return APIResponse(
                ok=False,
                status_code=None,
                error="API returned a non-JSON response payload.",
            )

    def fetch_status(self) -> APIResponse:
        """Query API-Football's ``/status`` endpoint to verify key validity and quota."""
        return self.get("status")


class _TransientAPIError(RuntimeError):
    """Internal sentinel preventing failed API responses from being cached."""

    def __init__(self, response: APIResponse) -> None:
        super().__init__(response.error or "API error")
        self.response = response


@st.cache_data(ttl=load_api_settings().cache_ttl_seconds, show_spinner=False)
def _cached_get_payload(
    endpoint: str,
    params_items: tuple[tuple[str, str], ...],
    provider: str,
    base_url: str,
) -> APIResponse:
    # `provider` and `base_url` participate in the cache key so switching endpoints
    # never returns stale payloads from a previous provider.
    _ = (provider, base_url)
    client = FootballAPIClient()
    params = dict(params_items) if params_items else None
    result = client.get(endpoint, params=params)
    if not result.ok:
        raise _TransientAPIError(result)
    return result


def cached_api_get(
    endpoint: str,
    params: dict[str, Any] | None = None,
) -> APIResponse:
    """Cached GET helper that caches only successful responses."""
    settings = load_api_settings()
    if not settings.is_configured:
        return FootballAPIClient(settings).get(endpoint, params=params)

    params_items = tuple(
        sorted((str(k), str(v)) for k, v in (params or {}).items() if v is not None)
    )
    try:
        return _cached_get_payload(
            endpoint=endpoint,
            params_items=params_items,
            provider=settings.provider,
            base_url=settings.base_url,
        )
    except _TransientAPIError as exc:
        return exc.response
