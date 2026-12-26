"""API-Football v3 data-fetching service focused initially on Premier League data.

Uses ``services.api_client`` (Python Requests + secure key handling + caching)
and ``services.api_football_mapper`` to return clean Pandas DataFrames matching
the canonical schemas in ``data_processing.schemas``.

No fabricated records are returned on error or when credentials are absent;
failed fetches return an empty typed DataFrame alongside a clear error message.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pandas as pd

from config.settings import load_api_settings
from data_processing.schemas import empty_frame
from services.api_client import APIResponse, FootballAPIClient, RateLimitInfo, cached_api_get
from services.api_football_mapper import (
    map_fixtures_response,
    map_players_response,
    map_standings_response,
    map_teams_response,
    map_top_assists_response,
    map_top_scorers_response,
    split_fixtures_and_results,
)


@dataclass(frozen=True)
class PagingInfo:
    """Pagination metadata returned by API-Football endpoints."""

    current: int = 1
    total: int = 1


@dataclass(frozen=True)
class FetchResult:
    """Structured result returned by every API-Football fetch function."""

    ok: bool
    data: pd.DataFrame
    error: str | None = None
    endpoint: str = ""
    params: dict[str, Any] | None = None
    paging: PagingInfo | None = None
    rate_limit: RateLimitInfo | None = None
    source: str = "api-football"

    @property
    def record_count(self) -> int:
        return int(len(self.data))


def _resolve_competition(
    league_id: int | None,
    season: int | None,
) -> tuple[int, int]:
    settings = load_api_settings()
    resolved_league = league_id if league_id is not None else settings.default_league_id
    resolved_season = season if season is not None else settings.default_season
    return resolved_league, resolved_season


def _extract_paging(payload: Any) -> PagingInfo | None:
    if not isinstance(payload, dict):
        return None
    paging = payload.get("paging")
    if not isinstance(paging, dict):
        return None
    current = paging.get("current")
    total = paging.get("total")
    try:
        return PagingInfo(current=int(current or 1), total=int(total or 1))
    except (TypeError, ValueError):
        return None


def _failure_result(
    schema_name: str,
    endpoint: str,
    params: dict[str, Any],
    response: APIResponse,
) -> FetchResult:
    return FetchResult(
        ok=False,
        data=empty_frame(schema_name),
        error=response.error or "Unknown API error.",
        endpoint=endpoint,
        params=params,
        rate_limit=response.rate_limit,
    )


def test_api_connection() -> APIResponse:
    """Explicitly check API-Football key validity and quota via ``/status``."""
    client = FootballAPIClient()
    return client.fetch_status()


def fetch_league_info(
    league_id: int | None = None,
    season: int | None = None,
) -> APIResponse:
    """Query ``/leagues`` to inspect plan-accessible seasons and endpoint coverage."""
    league, yr = _resolve_competition(league_id, season)
    params: dict[str, Any] = {"id": league, "season": yr}
    return cached_api_get("leagues", params=params)


def fetch_teams(
    league_id: int | None = None,
    season: int | None = None,
) -> FetchResult:
    """Fetch club metadata and venue information for a league season."""
    league, yr = _resolve_competition(league_id, season)
    endpoint = "teams"
    params = {"league": league, "season": yr}

    response = cached_api_get(endpoint, params=params)
    if not response.ok:
        return _failure_result("team_profiles", endpoint, params, response)

    df = map_teams_response(response.data, league_id=league, season=yr)
    return FetchResult(
        ok=True,
        data=df,
        endpoint=endpoint,
        params=params,
        paging=_extract_paging(response.data),
        rate_limit=response.rate_limit,
    )


def fetch_standings(
    league_id: int | None = None,
    season: int | None = None,
) -> FetchResult:
    """Fetch league standings including home/away splits and recent form."""
    league, yr = _resolve_competition(league_id, season)
    endpoint = "standings"
    params = {"league": league, "season": yr}

    response = cached_api_get(endpoint, params=params)
    if not response.ok:
        return _failure_result("standings", endpoint, params, response)

    df = map_standings_response(response.data)
    return FetchResult(
        ok=True,
        data=df,
        endpoint=endpoint,
        params=params,
        paging=_extract_paging(response.data),
        rate_limit=response.rate_limit,
    )


def fetch_top_scorers(
    league_id: int | None = None,
    season: int | None = None,
) -> FetchResult:
    """Fetch league top goalscorers."""
    league, yr = _resolve_competition(league_id, season)
    endpoint = "players/topscorers"
    params = {"league": league, "season": yr}

    response = cached_api_get(endpoint, params=params)
    if not response.ok:
        return _failure_result("top_scorers", endpoint, params, response)

    df = map_top_scorers_response(response.data, league_id=league)
    return FetchResult(
        ok=True,
        data=df,
        endpoint=endpoint,
        params=params,
        paging=_extract_paging(response.data),
        rate_limit=response.rate_limit,
    )


def fetch_top_assists(
    league_id: int | None = None,
    season: int | None = None,
) -> FetchResult:
    """Fetch league top assist providers."""
    league, yr = _resolve_competition(league_id, season)
    endpoint = "players/topassists"
    params = {"league": league, "season": yr}

    response = cached_api_get(endpoint, params=params)
    if not response.ok:
        return _failure_result("top_assists", endpoint, params, response)

    df = map_top_assists_response(response.data, league_id=league)
    return FetchResult(
        ok=True,
        data=df,
        endpoint=endpoint,
        params=params,
        paging=_extract_paging(response.data),
        rate_limit=response.rate_limit,
    )


def fetch_fixtures(
    league_id: int | None = None,
    season: int | None = None,
    status: str | None = None,
    round_name: str | None = None,
    team_id: int | None = None,
) -> FetchResult:
    """Fetch league fixtures (upcoming, live, and completed) with optional filters."""
    league, yr = _resolve_competition(league_id, season)
    endpoint = "fixtures"
    params: dict[str, Any] = {"league": league, "season": yr}
    if status:
        params["status"] = status
    if round_name:
        params["round"] = round_name
    if team_id is not None:
        params["team"] = team_id

    response = cached_api_get(endpoint, params=params)
    if not response.ok:
        return _failure_result("fixtures", endpoint, params, response)

    df = map_fixtures_response(response.data)
    return FetchResult(
        ok=True,
        data=df,
        endpoint=endpoint,
        params=params,
        paging=_extract_paging(response.data),
        rate_limit=response.rate_limit,
    )


def fetch_match_results(
    league_id: int | None = None,
    season: int | None = None,
    team_id: int | None = None,
) -> FetchResult:
    """Fetch completed match results only (``FT``, ``AET``, ``PEN``)."""
    result = fetch_fixtures(
        league_id=league_id,
        season=season,
        status="FT-AET-PEN",
        team_id=team_id,
    )
    if not result.ok:
        return result
    _, completed = split_fixtures_and_results(result.data)
    return FetchResult(
        ok=True,
        data=completed,
        endpoint=result.endpoint,
        params=result.params,
        paging=result.paging,
        rate_limit=result.rate_limit,
    )


def fetch_players(
    league_id: int | None = None,
    season: int | None = None,
    page: int = 1,
    team_id: int | None = None,
    search: str | None = None,
) -> FetchResult:
    """Fetch one page of player statistics from ``/players``."""
    league, yr = _resolve_competition(league_id, season)
    endpoint = "players"
    params: dict[str, Any] = {"league": league, "season": yr, "page": max(1, int(page))}
    if team_id is not None:
        params["team"] = team_id
    if search:
        params["search"] = search.strip()

    response = cached_api_get(endpoint, params=params)
    if not response.ok:
        return _failure_result("players", endpoint, params, response)

    df = map_players_response(response.data, league_id=league)
    return FetchResult(
        ok=True,
        data=df,
        endpoint=endpoint,
        params=params,
        paging=_extract_paging(response.data),
        rate_limit=response.rate_limit,
    )


def fetch_players_paginated(
    league_id: int | None = None,
    season: int | None = None,
    max_pages: int = 3,
    team_id: int | None = None,
) -> FetchResult:
    """Fetch multiple pages of player stats with a strict ``max_pages`` quota guard.

    API-Football returns 20 players per page. Capping ``max_pages`` prevents
    accidental exhaustion of daily free-tier request quotas.
    """
    league, yr = _resolve_competition(league_id, season)
    safe_cap = max(1, int(max_pages))
    frames: list[pd.DataFrame] = []
    last_paging: PagingInfo | None = None
    last_rate_limit: RateLimitInfo | None = None

    for page_num in range(1, safe_cap + 1):
        page_result = fetch_players(
            league_id=league,
            season=yr,
            page=page_num,
            team_id=team_id,
        )
        if not page_result.ok:
            if frames:
                combined = pd.concat(frames, ignore_index=True)
                return FetchResult(
                    ok=False,
                    data=combined,
                    error=f"Stopped on page {page_num}: {page_result.error}",
                    endpoint="players",
                    params={"league": league, "season": yr, "max_pages": safe_cap},
                    paging=last_paging,
                    rate_limit=page_result.rate_limit or last_rate_limit,
                )
            return page_result

        if not page_result.data.empty:
            frames.append(page_result.data)

        last_paging = page_result.paging
        last_rate_limit = page_result.rate_limit
        if last_paging is None or page_num >= last_paging.total:
            break

    combined_df = pd.concat(frames, ignore_index=True) if frames else empty_frame("players")
    return FetchResult(
        ok=True,
        data=combined_df,
        endpoint="players",
        params={"league": league, "season": yr, "max_pages": safe_cap},
        paging=last_paging,
        rate_limit=last_rate_limit,
    )
