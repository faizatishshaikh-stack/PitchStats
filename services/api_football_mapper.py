"""Pure mapping functions converting API-Football v3 JSON into canonical DataFrames.

All functions are side-effect free and safe on empty or partial payloads. They
never invent missing statistics — unavailable fields remain ``None`` / ``NaN``.
"""

from __future__ import annotations

import re
from typing import Any

import pandas as pd

from data_processing.schemas import (
    FIXTURE_COLUMNS,
    LEAGUE_STANDINGS_COLUMNS,
    PLAYER_COLUMNS,
    TEAM_PROFILE_COLUMNS,
    TOP_ASSISTS_COLUMNS,
    TOP_SCORERS_COLUMNS,
    empty_frame,
)

SOURCE_TAG = "api-football"
FINISHED_MATCH_STATUSES = frozenset({"FT", "AET", "PEN"})


def _safe_float(value: Any) -> float | None:
    if value is None or value == "":
        return None
    if isinstance(value, str):
        cleaned = value.strip().rstrip("%")
        if not cleaned:
            return None
        value = cleaned
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _safe_int(value: Any) -> int | None:
    parsed = _safe_float(value)
    if parsed is None:
        return None
    return int(round(parsed))


def _safe_per_90(value: Any, minutes: Any) -> float | None:
    val = _safe_float(value)
    mins = _safe_float(minutes)
    if val is None or mins is None or mins <= 0:
        return None
    return round((val / mins) * 90.0, 2)


def _extract_matchday(round_label: Any) -> int | None:
    """Parse trailing integer matchday from labels like ``Regular Season - 38``."""
    if not isinstance(round_label, str):
        return None
    match = re.search(r"(\d+)\s*$", round_label.strip())
    return int(match.group(1)) if match else None


def _get_response_items(payload: Any) -> list[dict[str, Any]]:
    if not isinstance(payload, dict):
        return []
    items = payload.get("response")
    return items if isinstance(items, list) else []


def _get_primary_stat_block(entry: dict[str, Any], league_id: int | None = None) -> dict[str, Any]:
    """Select the league-matching statistics block from a player API entry."""
    stats_list = entry.get("statistics")
    if not isinstance(stats_list, list) or not stats_list:
        return {}
    if league_id is not None:
        for block in stats_list:
            if isinstance(block, dict) and block.get("league", {}).get("id") == league_id:
                return block
    first = stats_list[0]
    return first if isinstance(first, dict) else {}


def map_players_response(
    payload: Any,
    league_id: int | None = None,
) -> pd.DataFrame:
    """Map ``/players`` JSON payload into the canonical ``players`` DataFrame."""
    items = _get_response_items(payload)
    if not items:
        return empty_frame("players")

    rows: list[dict[str, Any]] = []
    for entry in items:
        if not isinstance(entry, dict):
            continue
        player = entry.get("player") or {}
        stat = _get_primary_stat_block(entry, league_id=league_id)
        team = stat.get("team") or {}
        league = stat.get("league") or {}
        games = stat.get("games") or {}
        shots = stat.get("shots") or {}
        goals = stat.get("goals") or {}
        passes = stat.get("passes") or {}
        tackles = stat.get("tackles") or {}
        duels = stat.get("duels") or {}
        dribbles = stat.get("dribbles") or {}
        fouls = stat.get("fouls") or {}
        cards = stat.get("cards") or {}
        penalty = stat.get("penalty") or {}

        rows.append(
            {
                "player_id": player.get("id"),
                "player_name": player.get("name"),
                "firstname": player.get("firstname"),
                "lastname": player.get("lastname"),
                "team_id": team.get("id"),
                "team": team.get("name"),
                "league_id": league.get("id"),
                "league": league.get("name"),
                "season": league.get("season"),
                "position": games.get("position"),
                "age": _safe_int(player.get("age")),
                "nationality": player.get("nationality"),
                "height": player.get("height"),
                "weight": player.get("weight"),
                "injured": player.get("injured"),
                # API-Football v3 spells this key "appearences".
                "appearances": _safe_int(games.get("appearences")),
                "lineups": _safe_int(games.get("lineups")),
                "minutes": _safe_int(games.get("minutes")),
                "rating": _safe_float(games.get("rating")),
                "goals": _safe_int(goals.get("total")),
                "assists": _safe_int(goals.get("assists")),
                "shots": _safe_int(shots.get("total")),
                "shots_on_target": _safe_int(shots.get("on")),
                # Expected metrics are not provided on standard API-Football /players.
                # Kept as None so historical CSV/Excel datasets can enrich them later.
                "xg": None,
                "xa": None,
                "passes_total": _safe_int(passes.get("total")),
                "key_passes": _safe_int(passes.get("key")),
                "pass_completion_pct": _safe_float(passes.get("accuracy")),
                "tackles": _safe_int(tackles.get("total")),
                "blocks": _safe_int(tackles.get("blocks")),
                "interceptions": _safe_int(tackles.get("interceptions")),
                "duels_total": _safe_int(duels.get("total")),
                "duels_won": _safe_int(duels.get("won")),
                "dribbles_attempts": _safe_int(dribbles.get("attempts")),
                "dribbles_success": _safe_int(dribbles.get("success")),
                "fouls_drawn": _safe_int(fouls.get("drawn")),
                "fouls_committed": _safe_int(fouls.get("committed")),
                "yellow_cards": _safe_int(cards.get("yellow")),
                "yellow_red_cards": _safe_int(cards.get("yellowred")),
                "red_cards": _safe_int(cards.get("red")),
                "penalties_scored": _safe_int(penalty.get("scored")),
                "penalties_missed": _safe_int(penalty.get("missed")),
                "photo_url": player.get("photo"),
                "source": SOURCE_TAG,
            }
        )

    return pd.DataFrame(rows, columns=list(PLAYER_COLUMNS)) if rows else empty_frame("players")


def map_top_scorers_response(
    payload: Any,
    league_id: int | None = None,
) -> pd.DataFrame:
    """Map ``/players/topscorers`` JSON payload into ``top_scorers`` DataFrame."""
    items = _get_response_items(payload)
    if not items:
        return empty_frame("top_scorers")

    rows: list[dict[str, Any]] = []
    for idx, entry in enumerate(items, start=1):
        if not isinstance(entry, dict):
            continue
        player = entry.get("player") or {}
        stat = _get_primary_stat_block(entry, league_id=league_id)
        team = stat.get("team") or {}
        league = stat.get("league") or {}
        games = stat.get("games") or {}
        goals = stat.get("goals") or {}
        shots = stat.get("shots") or {}
        penalty = stat.get("penalty") or {}

        minutes = _safe_int(games.get("minutes"))
        goals_total = _safe_int(goals.get("total"))

        rows.append(
            {
                "rank": idx,
                "player_id": player.get("id"),
                "player_name": player.get("name"),
                "team_id": team.get("id"),
                "team": team.get("name"),
                "league_id": league.get("id"),
                "league": league.get("name"),
                "season": league.get("season"),
                "position": games.get("position"),
                "appearances": _safe_int(games.get("appearences")),
                "minutes": minutes,
                "goals": goals_total,
                "penalties_scored": _safe_int(penalty.get("scored")),
                "assists": _safe_int(goals.get("assists")),
                "shots": _safe_int(shots.get("total")),
                "shots_on_target": _safe_int(shots.get("on")),
                "goals_per_90": _safe_per_90(goals_total, minutes),
                "rating": _safe_float(games.get("rating")),
                "photo_url": player.get("photo"),
                "source": SOURCE_TAG,
            }
        )

    return (
        pd.DataFrame(rows, columns=list(TOP_SCORERS_COLUMNS))
        if rows
        else empty_frame("top_scorers")
    )


def map_top_assists_response(
    payload: Any,
    league_id: int | None = None,
) -> pd.DataFrame:
    """Map ``/players/topassists`` JSON payload into ``top_assists`` DataFrame."""
    items = _get_response_items(payload)
    if not items:
        return empty_frame("top_assists")

    rows: list[dict[str, Any]] = []
    for idx, entry in enumerate(items, start=1):
        if not isinstance(entry, dict):
            continue
        player = entry.get("player") or {}
        stat = _get_primary_stat_block(entry, league_id=league_id)
        team = stat.get("team") or {}
        league = stat.get("league") or {}
        games = stat.get("games") or {}
        goals = stat.get("goals") or {}
        passes = stat.get("passes") or {}

        minutes = _safe_int(games.get("minutes"))
        assists_total = _safe_int(goals.get("assists"))

        rows.append(
            {
                "rank": idx,
                "player_id": player.get("id"),
                "player_name": player.get("name"),
                "team_id": team.get("id"),
                "team": team.get("name"),
                "league_id": league.get("id"),
                "league": league.get("name"),
                "season": league.get("season"),
                "position": games.get("position"),
                "appearances": _safe_int(games.get("appearences")),
                "minutes": minutes,
                "assists": assists_total,
                "key_passes": _safe_int(passes.get("key")),
                "passes_total": _safe_int(passes.get("total")),
                "pass_completion_pct": _safe_float(passes.get("accuracy")),
                "goals": _safe_int(goals.get("total")),
                "assists_per_90": _safe_per_90(assists_total, minutes),
                "rating": _safe_float(games.get("rating")),
                "photo_url": player.get("photo"),
                "source": SOURCE_TAG,
            }
        )

    return (
        pd.DataFrame(rows, columns=list(TOP_ASSISTS_COLUMNS))
        if rows
        else empty_frame("top_assists")
    )


def map_teams_response(
    payload: Any,
    league_id: int | None = None,
    season: int | None = None,
) -> pd.DataFrame:
    """Map ``/teams`` JSON payload into ``team_profiles`` DataFrame."""
    items = _get_response_items(payload)
    if not items:
        return empty_frame("team_profiles")

    rows: list[dict[str, Any]] = []
    for entry in items:
        if not isinstance(entry, dict):
            continue
        team = entry.get("team") or {}
        venue = entry.get("venue") or {}
        rows.append(
            {
                "team_id": team.get("id"),
                "team": team.get("name"),
                "code": team.get("code"),
                "country": team.get("country"),
                "founded": _safe_int(team.get("founded")),
                "is_national": team.get("national"),
                "league_id": league_id,
                "season": season,
                "venue_id": venue.get("id"),
                "venue_name": venue.get("name"),
                "venue_city": venue.get("city"),
                "venue_address": venue.get("address"),
                "venue_capacity": _safe_int(venue.get("capacity")),
                "venue_surface": venue.get("surface"),
                "logo_url": team.get("logo"),
                "source": SOURCE_TAG,
            }
        )

    return (
        pd.DataFrame(rows, columns=list(TEAM_PROFILE_COLUMNS))
        if rows
        else empty_frame("team_profiles")
    )


def map_standings_response(payload: Any) -> pd.DataFrame:
    """Map ``/standings`` JSON payload into the canonical ``standings`` DataFrame."""
    items = _get_response_items(payload)
    if not items:
        return empty_frame("standings")

    rows: list[dict[str, Any]] = []
    for entry in items:
        if not isinstance(entry, dict):
            continue
        league = entry.get("league") or {}
        groups = league.get("standings") or []
        for group_table in groups:
            if not isinstance(group_table, list):
                continue
            for item in group_table:
                if not isinstance(item, dict):
                    continue
                team = item.get("team") or {}
                all_stats = item.get("all") or {}
                home_stats = item.get("home") or {}
                away_stats = item.get("away") or {}
                all_goals = all_stats.get("goals") or {}
                home_goals = home_stats.get("goals") or {}
                away_goals = away_stats.get("goals") or {}

                played = _safe_int(all_stats.get("played"))
                points = _safe_int(item.get("points"))
                ppm = (
                    round(points / played, 2)
                    if points is not None and played is not None and played > 0
                    else None
                )

                rows.append(
                    {
                        "rank": _safe_int(item.get("rank")),
                        "team_id": team.get("id"),
                        "team": team.get("name"),
                        "league_id": league.get("id"),
                        "league": league.get("name"),
                        "season": league.get("season"),
                        "group": item.get("group"),
                        "matches_played": played,
                        "wins": _safe_int(all_stats.get("win")),
                        "draws": _safe_int(all_stats.get("draw")),
                        "losses": _safe_int(all_stats.get("lose")),
                        "goals_for": _safe_int(all_goals.get("for")),
                        "goals_against": _safe_int(all_goals.get("against")),
                        "goal_difference": _safe_int(item.get("goalsDiff")),
                        "points": points,
                        "points_per_match": ppm,
                        "form": item.get("form"),
                        "status": item.get("status"),
                        "description": item.get("description"),
                        "home_played": _safe_int(home_stats.get("played")),
                        "home_wins": _safe_int(home_stats.get("win")),
                        "home_draws": _safe_int(home_stats.get("draw")),
                        "home_losses": _safe_int(home_stats.get("lose")),
                        "home_goals_for": _safe_int(home_goals.get("for")),
                        "home_goals_against": _safe_int(home_goals.get("against")),
                        "away_played": _safe_int(away_stats.get("played")),
                        "away_wins": _safe_int(away_stats.get("win")),
                        "away_draws": _safe_int(away_stats.get("draw")),
                        "away_losses": _safe_int(away_stats.get("lose")),
                        "away_goals_for": _safe_int(away_goals.get("for")),
                        "away_goals_against": _safe_int(away_goals.get("against")),
                        "logo_url": team.get("logo"),
                        "updated_at": item.get("update"),
                        "source": SOURCE_TAG,
                    }
                )

    return (
        pd.DataFrame(rows, columns=list(LEAGUE_STANDINGS_COLUMNS))
        if rows
        else empty_frame("standings")
    )


def map_fixtures_response(payload: Any) -> pd.DataFrame:
    """Map ``/fixtures`` JSON payload into the canonical ``fixtures`` DataFrame."""
    items = _get_response_items(payload)
    if not items:
        return empty_frame("fixtures")

    rows: list[dict[str, Any]] = []
    for entry in items:
        if not isinstance(entry, dict):
            continue
        fixture = entry.get("fixture") or {}
        venue = fixture.get("venue") or {}
        status = fixture.get("status") or {}
        league = entry.get("league") or {}
        teams = entry.get("teams") or {}
        home = teams.get("home") or {}
        away = teams.get("away") or {}
        goals = entry.get("goals") or {}
        score = entry.get("score") or {}
        halftime = score.get("halftime") or {}
        fulltime = score.get("fulltime") or {}

        status_short = status.get("short")
        round_label = league.get("round")

        rows.append(
            {
                "match_id": fixture.get("id"),
                "date": fixture.get("date"),
                "timestamp": _safe_int(fixture.get("timestamp")),
                "league_id": league.get("id"),
                "league": league.get("name"),
                "season": league.get("season"),
                "round": round_label,
                "matchday": _extract_matchday(round_label),
                "status_short": status_short,
                "status_long": status.get("long"),
                "elapsed": _safe_int(status.get("elapsed")),
                "is_finished": status_short in FINISHED_MATCH_STATUSES,
                "home_team_id": home.get("id"),
                "home_team": home.get("name"),
                "away_team_id": away.get("id"),
                "away_team": away.get("name"),
                "home_goals": _safe_int(goals.get("home")),
                "away_goals": _safe_int(goals.get("away")),
                "halftime_home": _safe_int(halftime.get("home")),
                "halftime_away": _safe_int(halftime.get("away")),
                "fulltime_home": _safe_int(fulltime.get("home")),
                "fulltime_away": _safe_int(fulltime.get("away")),
                "home_winner": home.get("winner"),
                "away_winner": away.get("winner"),
                "referee": fixture.get("referee"),
                "venue": venue.get("name"),
                "venue_city": venue.get("city"),
                "source": SOURCE_TAG,
            }
        )

    return pd.DataFrame(rows, columns=list(FIXTURE_COLUMNS)) if rows else empty_frame("fixtures")


def split_fixtures_and_results(
    fixtures_df: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Separate a canonical ``fixtures`` DataFrame into ``(upcoming, completed_results)``."""
    if fixtures_df is None or fixtures_df.empty:
        return empty_frame("fixtures"), empty_frame("fixtures")

    finished_mask = fixtures_df["is_finished"].fillna(False).astype(bool)
    upcoming = fixtures_df.loc[~finished_mask].reset_index(drop=True)
    completed = fixtures_df.loc[finished_mask].reset_index(drop=True)
    return upcoming, completed
