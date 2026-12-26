"""Caching helpers wrapping Streamlit's cache_data API for datasets and API calls."""

from __future__ import annotations

import streamlit as st

from config.settings import get_dataset_cache_ttl, load_api_settings


def get_cache_configuration() -> dict[str, int]:
    """Return active TTL configuration (seconds) for dataset and API caches."""
    api_settings = load_api_settings()
    return {
        "api_ttl_seconds": api_settings.cache_ttl_seconds,
        "dataset_ttl_seconds": get_dataset_cache_ttl(),
    }


def clear_all_data_caches() -> None:
    """Clear all cached API responses and loaded dataset frames."""
    st.cache_data.clear()
