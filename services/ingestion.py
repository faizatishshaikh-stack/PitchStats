"""End-to-end API-Football ingestion, cleaning, validation, and snapshot orchestration.

Coordinates ``services.api_football`` -> ``data_processing.cleaning`` ->
``data_processing.validation`` -> ``data_processing.storage``.

Designed to respect API-Football's 100 requests/day free-tier limit:
- Reads configurable ``league_id`` and ``season`` from ``config.settings``.
- Reuses saved processed CSV snapshots unless ``force_refresh=True``.
- Caps player pagination with ``max_player_pages`` (default 2 pages = ~40 players).
- Records exact record counts, validation results, errors, and remaining quota.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import pandas as pd

from config.settings import load_api_settings
from data_processing.cleaning import clean_dataset
from data_processing.schemas import empty_frame
from data_processing.storage import (
    DATASET_NAMES,
    dataset_exists,
    get_snapshot_dir,
    load_metadata,
    load_processed_dataset,
    save_dataset,
    save_metadata,
)
from data_processing.validation import ValidationReport, validate_dataset
from services.api_client import RateLimitInfo
from services.api_football import (
    FetchResult,
    fetch_fixtures,
    fetch_league_info,
    fetch_players_paginated,
    fetch_standings,
    fetch_teams,
    fetch_top_assists,
    fetch_top_scorers,
)
from services.api_football_mapper import split_fixtures_and_results


@dataclass
class CategoryIngestionStatus:
    """Outcome summary for one ingested dataset category."""

    dataset: str
    ok: bool
    source_action: str  # "fetched", "loaded_from_disk", "failed", "skipped"
    record_count: int
    error: str | None = None
    paging_current: int | None = None
    paging_total: int | None = None
    validation: ValidationReport | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "dataset": self.dataset,
            "ok": self.ok,
            "source_action": self.source_action,
            "record_count": self.record_count,
            "error": self.error,
            "paging_current": self.paging_current,
            "paging_total": self.paging_total,
            "validation": self.validation.to_dict() if self.validation else None,
        }


@dataclass
class IngestionBundle:
    """Container holding all processed DataFrames and ingestion diagnostics."""

    league_id: int
    season: int
    datasets: dict[str, pd.DataFrame] = field(default_factory=dict)
    statuses: dict[str, CategoryIngestionStatus] = field(default_factory=dict)
    coverage: dict[str, Any] = field(default_factory=dict)
    rate_limit: RateLimitInfo | None = None
    requests_attempted: int = 0
    unavailable_notes: list[str] = field(default_factory=list)

    @property
    def fixtures_upcoming(self) -> pd.DataFrame:
        upcoming, _ = split_fixtures_and_results(
            self.datasets.get("fixtures", empty_frame("fixtures"))
        )
        return upcoming

    @property
    def match_results(self) -> pd.DataFrame:
        _, completed = split_fixtures_and_results(
            self.datasets.get("fixtures", empty_frame("fixtures"))
        )
        return completed

    def to_metadata(self) -> dict[str, Any]:
        return {
            "provider": "api-football",
            "league_id": self.league_id,
            "season": self.season,
            "snapshot_dir": str(get_snapshot_dir(self.league_id, self.season)),
            "requests_attempted": self.requests_attempted,
            "rate_limit": (
                {
                    "limit": self.rate_limit.limit,
                    "remaining": self.rate_limit.remaining,
                }
                if self.rate_limit
                else None
            ),
            "coverage": self.coverage,
            "categories": {k: v.to_dict() for k, v in self.statuses.items()},
            "fixtures_split": {
                "upcoming_count": int(len(self.fixtures_upcoming)),
                "completed_results_count": int(len(self.match_results)),
            },
            "unavailable_notes": self.unavailable_notes,
        }


def _extract_coverage(payload: Any) -> dict[str, Any]:
    if not isinstance(payload, dict):
        return {}
    items = payload.get("response") or []
    if not items or not isinstance(items[0], dict):
        return {}
    league = items[0].get("league") or {}
    seasons = items[0].get("seasons") or []
    season_entry = seasons[0] if seasons else {}
    return {
        "league_name": league.get("name"),
        "country": (items[0].get("country") or {}).get("name"),
        "season_year": season_entry.get("year"),
        "season_start": season_entry.get("start"),
        "season_end": season_entry.get("end"),
        "current": season_entry.get("current"),
        "coverage": season_entry.get("coverage") or {},
    }


def _fetch_category(
    dataset_name: str,
    league_id: int,
    season: int,
    max_player_pages: int,
) -> tuple[FetchResult, int]:
    if dataset_name == "standings":
        return fetch_standings(league_id=league_id, season=season), 1
    if dataset_name == "team_profiles":
        return fetch_teams(league_id=league_id, season=season), 1
    if dataset_name == "top_scorers":
        return fetch_top_scorers(league_id=league_id, season=season), 1
    if dataset_name == "top_assists":
        return fetch_top_assists(league_id=league_id, season=season), 1
    if dataset_name == "fixtures":
        return fetch_fixtures(league_id=league_id, season=season), 1
    if dataset_name == "players":
        result = fetch_players_paginated(
            league_id=league_id,
            season=season,
            max_pages=max_player_pages,
        )
        # Estimate requests attempted by pages returned or max_pages cap.
        pages_hit = (
            min(max_player_pages, result.paging.total)
            if result.paging and result.paging.total
            else max_player_pages
        )
        return result, max(1, int(pages_hit))
    raise ValueError(f"Unsupported dataset category: {dataset_name}")


def ingest_competition_data(
    league_id: int | None = None,
    season: int | None = None,
    categories: tuple[str, ...] = DATASET_NAMES,
    max_player_pages: int = 2,
    force_refresh: bool = False,
    include_coverage_check: bool = True,
) -> IngestionBundle:
    """Retrieve, clean, validate, and persist API-Football datasets for a league season.

    Reuses saved local snapshots for any category that already exists on disk
    unless ``force_refresh=True``.
    """
    cfg = load_api_settings()
    resolved_league = league_id if league_id is not None else cfg.default_league_id
    resolved_season = season if season is not None else cfg.default_season

    bundle = IngestionBundle(league_id=resolved_league, season=resolved_season)
    existing_meta = load_metadata(resolved_league, resolved_season) or {}
    existing_categories = existing_meta.get("categories") or {}
    if existing_meta.get("coverage"):
        bundle.coverage = existing_meta["coverage"]
    if existing_meta.get("rate_limit"):
        rl = existing_meta["rate_limit"]
        bundle.rate_limit = RateLimitInfo(limit=rl.get("limit"), remaining=rl.get("remaining"))
    wrote_any_update = False

    # Optionally check /leagues once to record season & endpoint coverage flags.
    if include_coverage_check:
        cov_resp = fetch_league_info(league_id=resolved_league, season=resolved_season)
        bundle.requests_attempted += 1
        wrote_any_update = True
        if cov_resp.rate_limit:
            bundle.rate_limit = cov_resp.rate_limit
        if cov_resp.ok:
            bundle.coverage = _extract_coverage(cov_resp.data)
        else:
            bundle.unavailable_notes.append(
                f"League coverage check failed: {cov_resp.error}"
            )

    for name in categories:
        if not force_refresh and dataset_exists(name, resolved_league, resolved_season):
            df = load_processed_dataset(name, resolved_league, resolved_season)
            report = validate_dataset(name, df)
            prev_cat = existing_categories.get(name) or {}
            bundle.datasets[name] = df
            bundle.statuses[name] = CategoryIngestionStatus(
                dataset=name,
                ok=True,
                source_action="loaded_from_disk",
                record_count=int(len(df)),
                paging_current=prev_cat.get("paging_current"),
                paging_total=prev_cat.get("paging_total"),
                validation=report,
            )
            continue

        wrote_any_update = True

        result, req_count = _fetch_category(
            dataset_name=name,
            league_id=resolved_league,
            season=resolved_season,
            max_player_pages=max_player_pages,
        )
        bundle.requests_attempted += req_count
        if result.rate_limit:
            bundle.rate_limit = result.rate_limit

        cleaned = clean_dataset(name, result.data)
        report = validate_dataset(name, cleaned)
        bundle.datasets[name] = cleaned

        if result.ok:
            save_dataset(name, cleaned, resolved_league, resolved_season)
            bundle.statuses[name] = CategoryIngestionStatus(
                dataset=name,
                ok=True,
                source_action="fetched",
                record_count=int(len(cleaned)),
                paging_current=result.paging.current if result.paging else None,
                paging_total=result.paging.total if result.paging else None,
                validation=report,
            )
            # Note full pagination limits clearly without wasting quota.
            if (
                name == "players"
                and result.paging
                and result.paging.total > max_player_pages
            ):
                bundle.unavailable_notes.append(
                    f"Players pagination capped at {max_player_pages} of "
                    f"{result.paging.total} total pages to protect the 100/day free quota."
                )
        else:
            # Preserve partial rows if a paginated player fetch stopped mid-way.
            if not cleaned.empty:
                save_dataset(name, cleaned, resolved_league, resolved_season)
            bundle.statuses[name] = CategoryIngestionStatus(
                dataset=name,
                ok=False,
                source_action="failed",
                record_count=int(len(cleaned)),
                error=result.error,
                paging_current=result.paging.current if result.paging else None,
                paging_total=result.paging.total if result.paging else None,
                validation=report,
            )
            bundle.unavailable_notes.append(f"{name}: {result.error}")

    if wrote_any_update or not existing_meta:
        save_metadata(bundle.to_metadata(), resolved_league, resolved_season)
    return bundle


def get_cached_snapshot_summary(
    league_id: int | None = None,
    season: int | None = None,
) -> dict[str, Any] | None:
    """Return saved snapshot metadata without making any API request."""
    return load_metadata(league_id=league_id, season=season)
