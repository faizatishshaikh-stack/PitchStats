"""Unified facade exposing live data-source readiness to UI views."""

from __future__ import annotations

from dataclasses import dataclass

from config.settings import APISettings, load_api_settings
from data_processing.loaders import LocalDatasetInfo, discover_local_datasets


@dataclass(frozen=True)
class DataSourceStatus:
    """Snapshot of currently connected API settings and local dataset files."""

    api_settings: APISettings
    local_files: list[LocalDatasetInfo]

    @property
    def api_configured(self) -> bool:
        return self.api_settings.is_configured

    @property
    def has_local_datasets(self) -> bool:
        return len(self.local_files) > 0

    @property
    def has_any_source(self) -> bool:
        return self.api_configured or self.has_local_datasets

    @property
    def summary_label(self) -> str:
        if self.api_configured and self.has_local_datasets:
            return "API & Local Ready"
        if self.api_configured:
            return "API Configured"
        if self.has_local_datasets:
            return "Local Files Detected"
        return "Awaiting Data"


def get_data_source_status() -> DataSourceStatus:
    """Inspect environment/secrets and ``data/raw/`` without making network calls."""
    return DataSourceStatus(
        api_settings=load_api_settings(),
        local_files=discover_local_datasets(),
    )
