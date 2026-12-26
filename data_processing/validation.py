"""Structural and domain validation checks for ingested football datasets."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import pandas as pd

from data_processing.schemas import SCHEMA_REGISTRY

PRIMARY_KEYS: dict[str, list[str]] = {
    "standings": ["league_id", "season", "group", "team_id"],
    "team_profiles": ["team_id", "league_id", "season"],
    "players": ["player_id", "team_id", "league_id", "season"],
    "top_scorers": ["player_id", "team_id", "league_id", "season"],
    "top_assists": ["player_id", "team_id", "league_id", "season"],
    "fixtures": ["match_id"],
}

NON_NEGATIVE_COLUMNS: dict[str, list[str]] = {
    "standings": ["matches_played", "wins", "draws", "losses", "goals_for", "goals_against"],
    "team_profiles": ["venue_capacity"],
    "players": ["appearances", "minutes", "goals", "assists", "shots", "yellow_cards", "red_cards"],
    "top_scorers": ["appearances", "minutes", "goals"],
    "top_assists": ["appearances", "minutes", "assists"],
    "fixtures": ["home_goals", "away_goals"],
}


@dataclass(frozen=True)
class ValidationReport:
    """Quality summary generated for a single cleaned dataset."""

    dataset: str
    row_count: int
    column_count: int
    missing_columns: list[str] = field(default_factory=list)
    duplicate_rows: int = 0
    null_counts: dict[str, int] = field(default_factory=dict)
    fully_empty_columns: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def is_valid(self) -> bool:
        return len(self.missing_columns) == 0 and self.duplicate_rows == 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "dataset": self.dataset,
            "row_count": self.row_count,
            "column_count": self.column_count,
            "is_valid": self.is_valid,
            "missing_columns": self.missing_columns,
            "duplicate_rows": self.duplicate_rows,
            "fully_empty_columns": self.fully_empty_columns,
            "null_counts": self.null_counts,
            "warnings": self.warnings,
        }


def validate_dataset(schema_name: str, df: pd.DataFrame) -> ValidationReport:
    """Validate schema conformance, key uniqueness, missingness, and basic ranges."""
    expected_cols = list(SCHEMA_REGISTRY.get(schema_name, ()))
    if df is None:
        return ValidationReport(
            dataset=schema_name,
            row_count=0,
            column_count=0,
            missing_columns=expected_cols,
            warnings=["Dataset is None."],
        )

    missing_cols = [col for col in expected_cols if col not in df.columns]
    row_count = int(len(df))
    col_count = int(len(df.columns))
    warnings: list[str] = []

    if row_count == 0:
        warnings.append("Dataset contains zero rows.")
        return ValidationReport(
            dataset=schema_name,
            row_count=0,
            column_count=col_count,
            missing_columns=missing_cols,
            warnings=warnings,
        )

    keys = [k for k in PRIMARY_KEYS.get(schema_name, []) if k in df.columns]
    dup_count = int(df.duplicated(subset=keys).sum()) if keys else 0
    if dup_count > 0:
        warnings.append(f"Found {dup_count} duplicate row(s) on key {keys}.")

    null_counts = {
        col: int(count)
        for col, count in df.isna().sum().items()
        if int(count) > 0
    }
    fully_empty = [col for col, count in null_counts.items() if count == row_count]

    for col in NON_NEGATIVE_COLUMNS.get(schema_name, []):
        if col in df.columns:
            numeric = pd.to_numeric(df[col], errors="coerce")
            neg_count = int((numeric < 0).sum())
            if neg_count > 0:
                warnings.append(f"Column '{col}' has {neg_count} negative value(s).")

    return ValidationReport(
        dataset=schema_name,
        row_count=row_count,
        column_count=col_count,
        missing_columns=missing_cols,
        duplicate_rows=dup_count,
        null_counts=null_counts,
        fully_empty_columns=fully_empty,
        warnings=warnings,
    )
