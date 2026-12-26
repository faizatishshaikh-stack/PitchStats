"""Canonical dataset schemas and empty typed DataFrame factories.

These schemas define the target contracts shared by API-Football v3 responses
and future historical CSV/Excel datasets. Each schema includes a ``source``
column so records from different providers can be traced and merged safely.
"""

from __future__ import annotations

import pandas as pd

PLAYER_COLUMNS: tuple[str, ...] = (
    "player_id",
    "player_name",
    "firstname",
    "lastname",
    "team_id",
    "team",
    "league_id",
    "league",
    "season",
    "position",
    "age",
    "nationality",
    "height",
    "weight",
    "injured",
    "appearances",
    "lineups",
    "minutes",
    "rating",
    "goals",
    "assists",
    "shots",
    "shots_on_target",
    "xg",
    "xa",
    "passes_total",
    "key_passes",
    "pass_completion_pct",
    "tackles",
    "blocks",
    "interceptions",
    "duels_total",
    "duels_won",
    "dribbles_attempts",
    "dribbles_success",
    "fouls_drawn",
    "fouls_committed",
    "yellow_cards",
    "yellow_red_cards",
    "red_cards",
    "penalties_scored",
    "penalties_missed",
    "photo_url",
    "source",
)

TOP_SCORERS_COLUMNS: tuple[str, ...] = (
    "rank",
    "player_id",
    "player_name",
    "team_id",
    "team",
    "league_id",
    "league",
    "season",
    "position",
    "appearances",
    "minutes",
    "goals",
    "penalties_scored",
    "assists",
    "shots",
    "shots_on_target",
    "goals_per_90",
    "rating",
    "photo_url",
    "source",
)

TOP_ASSISTS_COLUMNS: tuple[str, ...] = (
    "rank",
    "player_id",
    "player_name",
    "team_id",
    "team",
    "league_id",
    "league",
    "season",
    "position",
    "appearances",
    "minutes",
    "assists",
    "key_passes",
    "passes_total",
    "pass_completion_pct",
    "goals",
    "assists_per_90",
    "rating",
    "photo_url",
    "source",
)

TEAM_PROFILE_COLUMNS: tuple[str, ...] = (
    "team_id",
    "team",
    "code",
    "country",
    "founded",
    "is_national",
    "league_id",
    "season",
    "venue_id",
    "venue_name",
    "venue_city",
    "venue_address",
    "venue_capacity",
    "venue_surface",
    "logo_url",
    "source",
)

TEAM_COLUMNS: tuple[str, ...] = (
    "team_id",
    "team",
    "league_id",
    "league",
    "season",
    "matches_played",
    "wins",
    "draws",
    "losses",
    "goals_for",
    "goals_against",
    "goal_difference",
    "points",
    "xg_for",
    "xg_against",
    "possession_pct",
    "shots_per_match",
    "clean_sheets",
    "source",
)

FIXTURE_COLUMNS: tuple[str, ...] = (
    "match_id",
    "date",
    "timestamp",
    "league_id",
    "league",
    "season",
    "round",
    "matchday",
    "status_short",
    "status_long",
    "elapsed",
    "is_finished",
    "home_team_id",
    "home_team",
    "away_team_id",
    "away_team",
    "home_goals",
    "away_goals",
    "halftime_home",
    "halftime_away",
    "fulltime_home",
    "fulltime_away",
    "home_winner",
    "away_winner",
    "referee",
    "venue",
    "venue_city",
    "source",
)

MATCH_COLUMNS: tuple[str, ...] = (
    "match_id",
    "date",
    "league",
    "season",
    "matchday",
    "home_team",
    "away_team",
    "home_goals",
    "away_goals",
    "home_xg",
    "away_xg",
    "home_possession_pct",
    "away_possession_pct",
    "home_shots",
    "away_shots",
    "venue",
    "source",
)

LEAGUE_STANDINGS_COLUMNS: tuple[str, ...] = (
    "rank",
    "team_id",
    "team",
    "league_id",
    "league",
    "season",
    "group",
    "matches_played",
    "wins",
    "draws",
    "losses",
    "goals_for",
    "goals_against",
    "goal_difference",
    "points",
    "points_per_match",
    "form",
    "status",
    "description",
    "home_played",
    "home_wins",
    "home_draws",
    "home_losses",
    "home_goals_for",
    "home_goals_against",
    "away_played",
    "away_wins",
    "away_draws",
    "away_losses",
    "away_goals_for",
    "away_goals_against",
    "logo_url",
    "updated_at",
    "source",
)

SCHEMA_REGISTRY: dict[str, tuple[str, ...]] = {
    "players": PLAYER_COLUMNS,
    "top_scorers": TOP_SCORERS_COLUMNS,
    "top_assists": TOP_ASSISTS_COLUMNS,
    "team_profiles": TEAM_PROFILE_COLUMNS,
    "teams": TEAM_COLUMNS,
    "standings": LEAGUE_STANDINGS_COLUMNS,
    "fixtures": FIXTURE_COLUMNS,
    "matches": MATCH_COLUMNS,
}


def empty_frame(schema_name: str) -> pd.DataFrame:
    """Return an empty DataFrame initialized with the requested schema columns."""
    if schema_name not in SCHEMA_REGISTRY:
        raise ValueError(f"Unknown dataset schema: {schema_name}")
    return pd.DataFrame(columns=list(SCHEMA_REGISTRY[schema_name]))


def get_schema_coverage(df: pd.DataFrame, schema_name: str) -> dict[str, list[str]]:
    """Compare a DataFrame's columns against a canonical schema without altering data."""
    expected = list(SCHEMA_REGISTRY.get(schema_name, ()))
    present = [col for col in expected if col in df.columns]
    missing = [col for col in expected if col not in df.columns]
    extra = [col for col in df.columns if col not in expected]
    return {"present": present, "missing": missing, "extra": extra}
