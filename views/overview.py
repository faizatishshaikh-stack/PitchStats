"""1. Overview Dashboard — default landing page powered by processed CSV snapshots."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from components.cards import render_kpi_row
from components.charts import (
    build_scoring_trend_chart,
    build_team_goals_scatter,
    build_team_points_bar,
    render_chart_placeholder,
    render_plotly_chart,
)
from components.empty_states import render_empty_state
from components.layout import (
    render_clean_table,
    render_page_header,
    render_section_heading,
    render_vertical_spacer,
)
from components.media import (
    player_photo_img_html,
    render_form_pills_html,
    render_highlight_card,
    render_player_cell_html,
    render_rank_badge_html,
    render_team_cell_html,
    team_logo_img_html,
)
from data_processing.analytics import (
    compute_matchday_scoring_trend,
    compute_season_highlights,
    compute_season_kpis,
    split_single_season_anomalies,
)
from data_processing.storage import (
    get_snapshot_dir,
    load_all_processed_datasets,
    load_metadata,
)
from services.data_service import DataSourceStatus


def _fmt_int(value: object) -> str:
    if value is None or pd.isna(value):
        return "—"
    return f"{int(value)}"


def _fmt_float(value: object, decimals: int = 2) -> str:
    if value is None or pd.isna(value):
        return "—"
    return f"{float(value):.{decimals}f}"


def _fmt_gd(value: object) -> str:
    if value is None or pd.isna(value):
        return "—"
    return f"{int(value):+d}"


def _build_team_id_lookup(standings: pd.DataFrame, team_profiles: pd.DataFrame) -> dict[str, int]:
    """Map team names to API-Football team IDs directly from loaded datasets."""
    lookup: dict[str, int] = {}
    for df in (standings, team_profiles):
        if df is None or df.empty or "team" not in df.columns or "team_id" not in df.columns:
            continue
        for _, r in df.iterrows():
            if pd.notna(r["team"]) and pd.notna(r["team_id"]):
                lookup.setdefault(str(r["team"]), int(r["team_id"]))
    return lookup


def _build_player_id_lookup(*frames: pd.DataFrame) -> dict[str, int]:
    """Map player names to API-Football player IDs directly from loaded datasets."""
    lookup: dict[str, int] = {}
    for df in frames:
        if df is None or df.empty or "player_name" not in df.columns or "player_id" not in df.columns:
            continue
        for _, r in df.iterrows():
            if pd.notna(r["player_name"]) and pd.notna(r["player_id"]):
                lookup.setdefault(str(r["player_name"]), int(r["player_id"]))
    return lookup


def _build_standings_rows(df: pd.DataFrame) -> list[list[str]]:
    rows: list[list[str]] = []
    for _, r in df.iterrows():
        rank_val = int(r["rank"]) if pd.notna(r.get("rank")) else None
        team_name = str(r.get("team")) if pd.notna(r.get("team")) else "—"
        team_id = int(r["team_id"]) if pd.notna(r.get("team_id")) else None
        form_str = str(r.get("form")) if pd.notna(r.get("form")) else None
        pts_str = f"__RAW__<strong>{_fmt_int(r.get('points'))}</strong>"

        rows.append(
            [
                render_rank_badge_html(rank_val, highlight_top=4),
                render_team_cell_html(team_name, team_id, size=22, bold=True),
                _fmt_int(r.get("matches_played")),
                _fmt_int(r.get("wins")),
                _fmt_int(r.get("draws")),
                _fmt_int(r.get("losses")),
                _fmt_int(r.get("goals_for")),
                _fmt_int(r.get("goals_against")),
                _fmt_gd(r.get("goal_difference")),
                pts_str,
                _fmt_float(r.get("points_per_match"), 2),
                render_form_pills_html(form_str),
            ]
        )
    return rows


def _build_scorers_rows(df: pd.DataFrame, limit: int = 10) -> list[list[str]]:
    rows: list[list[str]] = []
    for idx, (_, r) in enumerate(df.head(limit).iterrows(), start=1):
        player_name = str(r.get("player_name")) if pd.notna(r.get("player_name")) else "—"
        player_id = int(r["player_id"]) if pd.notna(r.get("player_id")) else None
        team_name = str(r.get("team")) if pd.notna(r.get("team")) else None
        team_id = int(r["team_id"]) if pd.notna(r.get("team_id")) else None

        rows.append(
            [
                render_rank_badge_html(idx, highlight_top=3),
                render_player_cell_html(
                    player_name=player_name,
                    player_id=player_id,
                    team_name=team_name,
                    team_id=team_id,
                    photo_size=34,
                ),
                _fmt_int(r.get("appearances")),
                f"__RAW__<strong>{_fmt_int(r.get('goals'))}</strong>",
                _fmt_int(r.get("penalties_scored")),
                _fmt_float(r.get("goals_per_90"), 2),
            ]
        )
    return rows


def _build_assists_rows(df: pd.DataFrame, limit: int = 10) -> list[list[str]]:
    rows: list[list[str]] = []
    for idx, (_, r) in enumerate(df.head(limit).iterrows(), start=1):
        player_name = str(r.get("player_name")) if pd.notna(r.get("player_name")) else "—"
        player_id = int(r["player_id"]) if pd.notna(r.get("player_id")) else None
        team_name = str(r.get("team")) if pd.notna(r.get("team")) else None
        team_id = int(r["team_id"]) if pd.notna(r.get("team_id")) else None

        rows.append(
            [
                render_rank_badge_html(idx, highlight_top=3),
                render_player_cell_html(
                    player_name=player_name,
                    player_id=player_id,
                    team_name=team_name,
                    team_id=team_id,
                    photo_size=34,
                ),
                _fmt_int(r.get("appearances")),
                f"__RAW__<strong>{_fmt_int(r.get('assists'))}</strong>",
                _fmt_int(r.get("key_passes")),
                _fmt_float(r.get("assists_per_90"), 2),
            ]
        )
    return rows


def _resolve_highlight_media(
    label: str,
    value: str,
    detail: str,
    team_lookup: dict[str, int],
    player_lookup: dict[str, int],
) -> str:
    """Select an authentic club emblem or player portrait for a highlight card."""
    if label in ("League Leader", "Best Attack", "Best Defence"):
        tid = team_lookup.get(value)
        return team_logo_img_html(tid, value, size=34)

    if label == "Highest-Scoring Match":
        matched: list[str] = []
        for team_name, tid in team_lookup.items():
            if team_name in value and len(matched) < 2:
                matched.append((value.find(team_name), team_logo_img_html(tid, team_name, size=24)))
        if matched:
            matched.sort(key=lambda item: item[0])
            return "".join(img for _, img in matched)

    if label == "Top Goal Involvement":
        for player_name, pid in player_lookup.items():
            if player_name in detail:
                return player_photo_img_html(pid, player_name, size=38)

    return ""


def render(status: DataSourceStatus) -> None:
    """Render the Overview Dashboard powered by saved local CSV snapshots."""
    cfg = status.api_settings
    datasets = load_all_processed_datasets(
        league_id=cfg.default_league_id,
        season=cfg.default_season,
    )
    metadata = load_metadata(
        league_id=cfg.default_league_id,
        season=cfg.default_season,
    )

    standings = datasets["standings"]
    team_profiles = datasets["team_profiles"]
    players = datasets["players"]
    top_scorers_raw = datasets["top_scorers"]
    top_assists_raw = datasets["top_assists"]
    fixtures = datasets["fixtures"]

    has_snapshot = any(
        not df.empty for df in (standings, team_profiles, players, top_scorers_raw, top_assists_raw, fixtures)
    )

    kpis = compute_season_kpis(
        standings=standings,
        team_profiles=team_profiles,
        players=players,
        fixtures=fixtures,
        metadata=metadata,
    )
    season_label = kpis["season_label"]
    league_name = kpis["league_name"]

    render_page_header(
        title="Overview Dashboard",
        subtitle=(
            f"{league_name} {season_label} performance summary calculated from local "
            "processed snapshots without making live API requests."
            if has_snapshot
            else "Central workspace awaiting processed football datasets for season analytics."
        ),
        section_group=f"Core  /  {league_name} {season_label}" if has_snapshot else "Core  /  Landing Page",
        status_label="Snapshot Loaded" if has_snapshot else status.summary_label,
        status_active=has_snapshot or status.has_any_source,
    )

    if not has_snapshot:
        render_empty_state(
            eyebrow="No Processed Snapshot Found",
            title="Overview data has not been ingested yet",
            message=(
                "Run the data ingestion pipeline (services/ingestion.py) to fetch and save "
                f"processed CSV files into {get_snapshot_dir(cfg.default_league_id, cfg.default_season)}. "
                "Once saved, this dashboard loads instantly from disk with zero API calls."
            ),
        )
        return

    # 1. Key Statistics Row
    player_caption = "Sample retrieved (partial league)"
    if kpis["players_paging_current"] and kpis["players_paging_total"]:
        player_caption = (
            f"Retrieved {kpis['players_paging_current']} of {kpis['players_paging_total']} API pages"
        )
    elif kpis["players_retrieved"] is not None:
        player_caption = "Saved sample (paginated API source)"

    matches_caption = (
        f"of {kpis['total_fixtures']} scheduled fixtures"
        if kpis["total_fixtures"] is not None
        else "Completed league fixtures"
    )
    goals_caption = (
        f"{kpis['avg_goals_per_match']:.2f} goals per match"
        if kpis["avg_goals_per_match"] is not None
        else "Verified match goals"
    )

    render_kpi_row(
        [
            (
                "Teams",
                f"{kpis['teams_count']:,}" if kpis["teams_count"] is not None else None,
                f"{league_name} clubs",
            ),
            (
                "Players Retrieved",
                f"{kpis['players_retrieved']:,}" if kpis["players_retrieved"] is not None else None,
                player_caption,
            ),
            (
                "Matches Played",
                f"{kpis['matches_played']:,}" if kpis["matches_played"] is not None else None,
                matches_caption,
            ),
            (
                "Total Goals",
                f"{kpis['total_goals']:,}" if kpis["total_goals"] is not None else None,
                goals_caption,
            ),
        ]
    )

    # 2. League Standings Preview
    render_section_heading(
        "League Standings Preview",
        meta=f"{league_name} {season_label} · Source: standings.csv",
    )
    if not standings.empty:
        toggle_left, toggle_right = st.columns(
            [1.4, 2.6], gap="medium", vertical_alignment="center"
        )
        with toggle_left:
            show_full_table = st.checkbox(
                f"Show full {len(standings)}-team table",
                value=False,
                key="overview_full_standings",
            )
        with toggle_right:
            st.markdown(
                '<div style="text-align:right;font-size:0.75rem;color:#697669;">'
                "Highlighted positions (1–4) indicate top-four table finishes"
                "</div>",
                unsafe_allow_html=True,
            )
        display_standings = standings if show_full_table else standings.head(10)
        render_clean_table(
            headers=["Pos", "Club", "MP", "W", "D", "L", "GF", "GA", "GD", "Pts", "PPM", "Form"],
            rows=_build_standings_rows(display_standings),
            alignments=[
                "center",
                "left",
                "right",
                "right",
                "right",
                "right",
                "right",
                "right",
                "right",
                "right",
                "right",
                "center",
            ],
        )
    else:
        render_empty_state(
            title="Standings data unavailable",
            message="No saved standings records were found for the active competition and season.",
        )

    # 3. Interactive Charts Row: Team Performance + Scoring Trend
    render_section_heading(
        "Team Performance & Scoring Trends",
        meta="Interactive Plotly charts · Hover points or bars for full breakdown",
    )
    chart_left, chart_right = st.columns(2, gap="medium")

    with chart_left:
        with st.container(border=True):
            st.markdown(
                '<div class="fppa-chart-frame-head">'
                '<span class="fppa-chart-frame-title">Team Performance Comparison</span>'
                '<span class="fppa-chart-frame-type">Club Emblems</span>'
                "</div>",
                unsafe_allow_html=True,
            )
            if not standings.empty:
                chart_mode = st.radio(
                    "Comparison view",
                    options=["Goals For vs. Against", "Points by Club"],
                    horizontal=True,
                    label_visibility="collapsed",
                    key="overview_team_chart_mode",
                )
                if chart_mode == "Goals For vs. Against":
                    render_plotly_chart(
                        build_team_goals_scatter(standings),
                        key="overview_goals_scatter",
                    )
                else:
                    render_plotly_chart(
                        build_team_points_bar(standings),
                        key="overview_points_bar",
                    )
            else:
                render_chart_placeholder(
                    title="Team Performance Comparison",
                    chart_type="Standings",
                    description="Load standings.csv to view team attacking vs. defensive performance.",
                )

    with chart_right:
        with st.container(border=True):
            st.markdown(
                '<div class="fppa-chart-frame-head">'
                '<span class="fppa-chart-frame-title">Goals per Match by Matchday</span>'
                '<span class="fppa-chart-frame-type">Fixture Data</span>'
                "</div>",
                unsafe_allow_html=True,
            )
            trend_df = compute_matchday_scoring_trend(fixtures)
            if not trend_df.empty:
                st.caption("Matchday scoring averages with 3-matchday rolling trendline.")
                render_plotly_chart(
                    build_scoring_trend_chart(
                        trend_df,
                        season_avg_gpm=kpis["avg_goals_per_match"],
                    ),
                    key="overview_scoring_trend",
                )
            else:
                render_chart_placeholder(
                    title="Goals per Match by Matchday",
                    chart_type="Time Series",
                    description="Load completed fixture records to view matchday scoring trends.",
                )

    # 4. Top Goal Scorers & Assist Providers
    max_apps = kpis["max_league_matches"]
    scorers_valid, scorers_flagged = split_single_season_anomalies(
        top_scorers_raw,
        max_appearances=max_apps,
    )
    assists_valid, assists_flagged = split_single_season_anomalies(
        top_assists_raw,
        max_appearances=max_apps,
    )

    render_section_heading(
        "Top Goal Scorers & Assist Providers",
        meta=f"Single-season records (≤ {max_apps} appearances)",
    )
    sc_col, as_col = st.columns(2, gap="medium")

    with sc_col:
        st.markdown(
            '<div class="fppa-subtable-head">'
            '<span class="fppa-subtable-title">Top Scorers</span>'
            '<span class="fppa-subtable-meta">Top 10 · Goals</span>'
            "</div>",
            unsafe_allow_html=True,
        )
        if not scorers_valid.empty:
            render_clean_table(
                headers=["#", "Player", "Apps", "Goals", "Pen", "G/90"],
                rows=_build_scorers_rows(scorers_valid, limit=10),
                alignments=["center", "left", "right", "right", "right", "right"],
            )
            if not scorers_flagged.empty:
                render_vertical_spacer("sm")
                st.caption(
                    f"{len(scorers_flagged)} API-Football record(s) with >{max_apps} appearances "
                    "were excluded from this single-season table to prevent multi-club/season inflation."
                )
                with st.expander(f"Inspect {len(scorers_flagged)} excluded raw scorer record(s)"):
                    render_clean_table(
                        headers=["Player", "Apps", "Minutes", "Goals", "Assists"],
                        rows=[
                            [
                                render_player_cell_html(
                                    player_name=str(r.get("player_name")),
                                    player_id=int(r["player_id"]) if pd.notna(r.get("player_id")) else None,
                                    team_name=str(r.get("team")) if pd.notna(r.get("team")) else None,
                                    team_id=int(r["team_id"]) if pd.notna(r.get("team_id")) else None,
                                    photo_size=30,
                                ),
                                _fmt_int(r.get("appearances")),
                                _fmt_int(r.get("minutes")),
                                _fmt_int(r.get("goals")),
                                _fmt_int(r.get("assists")),
                            ]
                            for _, r in scorers_flagged.iterrows()
                        ],
                        alignments=["left", "right", "right", "right", "right"],
                    )
        else:
            render_empty_state(
                title="Top scorers unavailable",
                message="No valid single-season scorer records were found in top_scorers.csv.",
            )

    with as_col:
        st.markdown(
            '<div class="fppa-subtable-head">'
            '<span class="fppa-subtable-title">Top Assists</span>'
            '<span class="fppa-subtable-meta">Top 10 · Assists</span>'
            "</div>",
            unsafe_allow_html=True,
        )
        if not assists_valid.empty:
            render_clean_table(
                headers=["#", "Player", "Apps", "Assists", "KP", "A/90"],
                rows=_build_assists_rows(assists_valid, limit=10),
                alignments=["center", "left", "right", "right", "right", "right"],
            )
            if not assists_flagged.empty:
                st.caption(
                    f"{len(assists_flagged)} record(s) with >{max_apps} appearances excluded."
                )
        else:
            render_empty_state(
                title="Top assists unavailable",
                message="No valid single-season assist records were found in top_assists.csv.",
            )

    # 5. Season Highlights with Club Emblems & Player Portraits
    highlights = compute_season_highlights(
        standings=standings,
        fixtures=fixtures,
        top_scorers_valid=scorers_valid,
        top_assists_valid=assists_valid,
    )
    if highlights:
        team_lookup = _build_team_id_lookup(standings, team_profiles)
        player_lookup = _build_player_id_lookup(top_scorers_raw, top_assists_raw, players)

        render_section_heading(
            "Season Highlights",
            meta="Calculated directly from verified season datasets",
        )
        for row_start in range(0, len(highlights), 3):
            row_items = highlights[row_start : row_start + 3]
            cols = st.columns(3, gap="medium")
            for col, (label, value, detail) in zip(cols, row_items):
                with col:
                    media_html = _resolve_highlight_media(
                        label=label,
                        value=value,
                        detail=detail,
                        team_lookup=team_lookup,
                        player_lookup=player_lookup,
                    )
                    render_highlight_card(
                        label=label,
                        value=value,
                        detail=detail,
                        media_html=media_html,
                        tinted=(row_start // 3) % 2 == 1,
                    )
            if row_start + 3 < len(highlights):
                render_vertical_spacer("sm")

    # 6. Concise Data Scope Note
    render_vertical_spacer("md")
    snapshot_path = get_snapshot_dir(cfg.default_league_id, cfg.default_season)
    note_parts = [
        f"Data source: processed local CSV snapshot ({snapshot_path.name}).",
        "Club emblems and player photographs are cached locally from API-Football media CDN without consuming API data quota.",
        "Expected metrics (xG, xA) are unavailable in standard API-Football /players responses and are not displayed.",
    ]
    if kpis["players_retrieved"] is not None:
        if kpis["players_paging_current"] and kpis["players_paging_total"]:
            note_parts.append(
                f"Player profiles snapshot covers {kpis['players_retrieved']} retrieved records "
                f"({kpis['players_paging_current']} of {kpis['players_paging_total']} API pages)."
            )
        else:
            note_parts.append(
                f"Player profiles snapshot covers {kpis['players_retrieved']} retrieved records (partial league sample)."
            )
    st.caption(" ".join(note_parts))
