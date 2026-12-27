"""6. Performance Rankings — dedicated Premier League player leaderboards."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from components.charts import render_plotly_chart
from components.empty_states import render_empty_state
from components.layout import (
    render_clean_table,
    render_notice_banner,
    render_page_header,
    render_section_heading,
    render_vertical_spacer,
)
from components.media import render_player_cell_html, render_rank_badge_html
from components.player_charts import (
    build_minutes_vs_output_scatter,
    build_player_ranking_bar,
)
from components.rankings_charts import (
    build_attacking_profile_scatter,
    build_defensive_actions_stacked_bar,
    build_goals_assists_stacked_bar,
    render_top_three_podium,
)
from data_processing.rankings import (
    LEADERBOARD_BY_LABEL,
    LEADERBOARDS,
    build_rankings_sources,
    compute_ranked_table,
    get_rankings_meta,
)
from data_processing.storage import (
    get_snapshot_dir,
    load_all_processed_datasets,
    load_metadata,
)
from services.data_service import DataSourceStatus


def _fmt_int(value: object) -> str:
    if value is None or pd.isna(value):
        return "N/A"
    return f"{int(round(float(value))):,}"


def _fmt_float(value: object, decimals: int = 2) -> str:
    if value is None or pd.isna(value):
        return "N/A"
    return f"{float(value):.{decimals}f}"


def _build_table_headers_and_rows(
    ranked_df: pd.DataFrame,
    spec_key: str,
    primary_col: str,
    primary_label: str,
    value_fmt: str,
) -> tuple[list[str], list[list[str]], list[str], list[str]]:
    if spec_key == "best_attacking":
        headers = ["Rank", "Player", "Pos", "Apps", "G", "A", "SoT", "G+A/90", primary_label]
        aligns = ["center", "left", "center", "right", "right", "right", "right", "right", "right"]
    elif spec_key == "defensive_tackles":
        headers = ["Rank", "Player", "Pos", "Apps", "Minutes", "Tackles", "Int.", "Blocks"]
        aligns = ["center", "left", "center", "right", "right", "right", "right", "right"]
    elif spec_key == "goals_per_appearance":
        headers = ["Rank", "Player", "Pos", "Apps", "Minutes", "Goals", primary_label]
        aligns = ["center", "left", "center", "right", "right", "right", "right"]
    else:
        headers = ["Rank", "Player", "Pos", "Apps", "Minutes", "G", "A", primary_label]
        aligns = ["center", "left", "center", "right", "right", "right", "right", "right"]

    rows: list[list[str]] = []
    row_classes: list[str] = []
    for _, r in ranked_df.iterrows():
        b_rank = int(r["board_rank"]) if pd.notna(r.get("board_rank")) else None
        p_cell = render_player_cell_html(
            player_name=str(r["player_name"]),
            player_id=int(r["player_id"]) if pd.notna(r.get("player_id")) else None,
            team_name=str(r["team"]) if pd.notna(r.get("team")) else None,
            team_id=int(r["team_id"]) if pd.notna(r.get("team_id")) else None,
            photo_size=32,
        )
        pos_txt = str(r["position"]) if pd.notna(r.get("position")) else "N/A"
        apps_txt = _fmt_int(r.get("appearances"))
        mins_txt = _fmt_int(r.get("minutes"))
        primary_txt = (
            _fmt_float(r.get(primary_col), 1 if spec_key == "best_attacking" else 2)
            if value_fmt == "float"
            else _fmt_int(r.get(primary_col))
        )

        if spec_key == "best_attacking":
            row = [
                render_rank_badge_html(b_rank, highlight_top=3),
                p_cell,
                pos_txt,
                apps_txt,
                _fmt_int(r.get("goals")),
                _fmt_int(r.get("assists")),
                _fmt_int(r.get("shots_on_target")),
                _fmt_float(r.get("ga_per_90"), 2),
                f"__RAW__<strong>{primary_txt}</strong>",
            ]
        elif spec_key == "defensive_tackles":
            row = [
                render_rank_badge_html(b_rank, highlight_top=3),
                p_cell,
                pos_txt,
                apps_txt,
                mins_txt,
                f"__RAW__<strong>{_fmt_int(r.get('tackles'))}</strong>",
                _fmt_int(r.get("interceptions")),
                _fmt_int(r.get("blocks")),
            ]
        elif spec_key == "goals_per_appearance":
            row = [
                render_rank_badge_html(b_rank, highlight_top=3),
                p_cell,
                pos_txt,
                apps_txt,
                mins_txt,
                _fmt_int(r.get("goals")),
                f"__RAW__<strong>{primary_txt}</strong>",
            ]
        else:
            row = [
                render_rank_badge_html(b_rank, highlight_top=3),
                p_cell,
                pos_txt,
                apps_txt,
                mins_txt,
                _fmt_int(r.get("goals")),
                _fmt_int(r.get("assists")),
                f"__RAW__<strong>{primary_txt}</strong>",
            ]

        rows.append(row)
        row_classes.append("fppa-row--top4" if (b_rank is not None and b_rank <= 3) else "")

    return headers, rows, aligns, row_classes


def render(status: DataSourceStatus) -> None:
    """Render the dedicated Performance Rankings leaderboard page."""
    cfg = status.api_settings
    datasets = load_all_processed_datasets(
        league_id=cfg.default_league_id,
        season=cfg.default_season,
    )
    metadata = load_metadata(
        league_id=cfg.default_league_id,
        season=cfg.default_season,
    )

    meta = get_rankings_meta(metadata, fallback_season=cfg.default_season)
    league_name = meta["league_name"]
    season_label = meta["season_label"]
    pages_txt = (
        f"{meta['paging_current']} of {meta['paging_total']} API pages"
        if meta["paging_current"] and meta["paging_total"]
        else "partial paginated sample"
    )

    render_page_header(
        title="Performance Rankings",
        subtitle=(
            f"Season leaderboards across attacking, creative, playing-time, and defensive categories "
            f"for {league_name} {season_label}."
        ),
        section_group=f"Competitions  /  {league_name} {season_label}",
    )

    sources = build_rankings_sources(
        players=datasets["players"],
        top_scorers=datasets["top_scorers"],
        top_assists=datasets["top_assists"],
        max_appearances=38,
    )
    if sources["pool"].empty:
        render_empty_state(
            title="No player ranking datasets available",
            message=(
                f"Run the ingestion pipeline to save player CSV snapshots into "
                f"{get_snapshot_dir(cfg.default_league_id, cfg.default_season)}."
            ),
        )
        return

    # Subtle coverage notice
    render_notice_banner(
        "Coverage Notice",
        (
            "Scorer and assist rankings use league-wide leaderboards. Playing-time and defensive rankings "
            f"draw from the {len(sources['players'])}-player sample ({pages_txt}). "
            "Anomalous >38-appearance records are excluded, and missing statistics display as N/A."
        ),
    )

    # Category selector + compact filter bar
    render_section_heading(
        "Leaderboard Selector",
        meta="Switch category and refine by position, club, or minimum appearances",
    )

    board_labels = [spec.label for spec in LEADERBOARDS]
    selected_label = st.selectbox(
        "Ranking category",
        options=board_labels,
        index=0,
        key="rankings_category_select",
    )
    spec = LEADERBOARD_BY_LABEL[selected_label]

    raw_src = sources["pool"] if spec.source_key == "attacking" else sources.get(spec.source_key, pd.DataFrame())
    pos_opts = ["All Positions"] + sorted(raw_src["position"].dropna().astype(str).unique().tolist()) if not raw_src.empty else ["All Positions"]
    club_opts = ["All Clubs"] + sorted(raw_src["team"].dropna().astype(str).unique().tolist()) if not raw_src.empty else ["All Clubs"]

    fc1, fc2, fc3, fc4 = st.columns([1.05, 1.15, 1.05, 1.05], gap="medium")
    with fc1:
        pos_filter = st.selectbox("Position", options=pos_opts, index=0, key="rankings_pos_filter")
    with fc2:
        club_filter = st.selectbox("Club", options=club_opts, index=0, key="rankings_club_filter")
    with fc3:
        min_apps = st.slider(
            "Min. appearances",
            min_value=1,
            max_value=30,
            value=spec.default_min_apps,
            key=f"rankings_min_apps_{spec.key}",
        )
    with fc4:
        sort_mode = st.selectbox(
            "Sort order",
            options=["Highest First", "Lowest First", "Alphabetical", "Minutes Played"],
            index=0,
            key="rankings_sort_mode",
        )

    st.caption(f"{spec.description}  ·  {spec.scope_note}")

    ranked_df = compute_ranked_table(
        sources=sources,
        spec=spec,
        club=club_filter,
        position=pos_filter,
        min_appearances=min_apps,
        sort_mode=sort_mode,
        limit=20,
    )

    if ranked_df.empty:
        render_empty_state(
            title="No players match these leaderboard filters",
            message="Lower the minimum-appearances slider or reset the position/club filter.",
        )
        return

    # Top 3 Podium Strip
    render_section_heading(
        f"Top 3 — {spec.label}",
        meta=f"{len(ranked_df)} qualifying player(s)",
    )
    render_top_three_podium(
        ranked_df=ranked_df,
        metric_col=spec.metric_col,
        metric_label=spec.metric_label,
        value_fmt=spec.value_fmt,
    )

    # Full Ranked Table
    render_section_heading(
        f"{spec.label} Table",
        meta="Top 3 highlighted with green left accent bar",
    )
    headers, rows, aligns, row_classes = _build_table_headers_and_rows(
        ranked_df=ranked_df,
        spec_key=spec.key,
        primary_col=spec.metric_col,
        primary_label=spec.metric_label,
        value_fmt=spec.value_fmt,
    )
    render_clean_table(
        headers=headers,
        rows=rows,
        alignments=aligns,
        row_classes=row_classes,
    )

    # Interactive Visual Comparisons
    render_section_heading(
        "Visual Comparison",
        meta=f"Interactive charts for {spec.label}",
    )
    v_left, v_right = st.columns(2, gap="medium")
    with v_left:
        with st.container(border=True):
            st.markdown(
                '<div class="fppa-chart-frame-head">'
                f'<span class="fppa-chart-frame-title">{spec.label}</span>'
                '<span class="fppa-chart-frame-type">Ranking Bar</span>'
                "</div>",
                unsafe_allow_html=True,
            )
            chart_df = ranked_df.sort_values("board_rank", ascending=True).head(15)
            render_plotly_chart(
                build_player_ranking_bar(chart_df, spec.metric_col, spec.metric_label),
                key="rankings_primary_bar",
            )

    with v_right:
        with st.container(border=True):
            if spec.key == "best_attacking":
                st.markdown(
                    '<div class="fppa-chart-frame-head">'
                    '<span class="fppa-chart-frame-title">Shots on Target vs. Goals</span>'
                    '<span class="fppa-chart-frame-type">Attacking Profile</span>'
                    "</div>",
                    unsafe_allow_html=True,
                )
                atk_fig = build_attacking_profile_scatter(ranked_df)
                if atk_fig is not None:
                    render_plotly_chart(atk_fig, key="rankings_secondary_chart")
            elif spec.key == "defensive_tackles":
                st.markdown(
                    '<div class="fppa-chart-frame-head">'
                    '<span class="fppa-chart-frame-title">Defensive Actions Breakdown</span>'
                    '<span class="fppa-chart-frame-type">Stacked Bar</span>'
                    "</div>",
                    unsafe_allow_html=True,
                )
                def_fig = build_defensive_actions_stacked_bar(ranked_df.sort_values("board_rank"))
                if def_fig is not None:
                    render_plotly_chart(def_fig, key="rankings_secondary_chart")
            elif spec.key in ("top_scorers", "most_assists", "goal_contributions"):
                st.markdown(
                    '<div class="fppa-chart-frame-head">'
                    '<span class="fppa-chart-frame-title">Goals + Assists Split</span>'
                    '<span class="fppa-chart-frame-type">Stacked Bar</span>'
                    "</div>",
                    unsafe_allow_html=True,
                )
                ga_fig = build_goals_assists_stacked_bar(ranked_df.sort_values("board_rank"))
                if ga_fig is not None:
                    render_plotly_chart(ga_fig, key="rankings_secondary_chart")
                else:
                    render_empty_state(
                        title="Combined G+A unavailable",
                        message="Some ranked players lack recorded goals or assists values.",
                    )
            else:
                st.markdown(
                    '<div class="fppa-chart-frame-head">'
                    '<span class="fppa-chart-frame-title">Minutes Played vs. Goal Contributions</span>'
                    '<span class="fppa-chart-frame-type">Scatter Plot</span>'
                    "</div>",
                    unsafe_allow_html=True,
                )
                if ranked_df["goal_contributions"].notna().any():
                    render_plotly_chart(
                        build_minutes_vs_output_scatter(
                            ranked_df,
                            output_col="goal_contributions",
                            output_label="Goal Contributions (G+A)",
                        ),
                        key="rankings_secondary_chart",
                    )
                else:
                    render_empty_state(
                        title="Insufficient output data",
                        message="No qualifying G+A records exist in the current filtered view.",
                    )

    # Disclose excluded >38-appearance anomalies transparently
    flagged = sources["flagged"]
    if not flagged.empty:
        render_vertical_spacer("sm")
        with st.expander(
            f"Data integrity note: {len(flagged)} API-Football record(s) excluded (>38 appearances)"
        ):
            st.caption(
                "These raw API-Football records appear to aggregate multi-club or multi-season totals "
                "and are excluded from single-season rankings."
            )
            render_clean_table(
                headers=["Player", "Apps", "Minutes", "Goals", "Assists"],
                rows=[
                    [
                        render_player_cell_html(
                            player_name=str(r["player_name"]),
                            player_id=int(r["player_id"]) if pd.notna(r.get("player_id")) else None,
                            team_name=str(r["team"]) if pd.notna(r.get("team")) else None,
                            team_id=int(r["team_id"]) if pd.notna(r.get("team_id")) else None,
                            photo_size=28,
                        ),
                        _fmt_int(r.get("appearances")),
                        _fmt_int(r.get("minutes")),
                        _fmt_int(r.get("goals")),
                        _fmt_int(r.get("assists")),
                    ]
                    for _, r in flagged.iterrows()
                ],
                alignments=["left", "right", "right", "right", "right"],
            )

    render_vertical_spacer("md")
    st.caption(
        f"Data source: saved local CSV snapshots ({get_snapshot_dir(cfg.default_league_id, cfg.default_season).name}). "
        "Clearances, xG, and xA are unavailable in standard API-Football responses and are never ranked as zero."
    )
