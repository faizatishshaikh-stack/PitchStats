"""2. Player Analytics — player explorer, profiles, breakdowns, and rankings."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from components.charts import render_plotly_chart
from components.empty_states import render_empty_state
from components.layout import (
    render_clean_table,
    render_page_header,
    render_section_heading,
    render_vertical_spacer,
)
from components.media import (
    render_entity_profile_card,
    render_player_cell_html,
    render_rank_badge_html,
)
from components.player_charts import (
    build_minutes_vs_output_scatter,
    build_player_ranking_bar,
    build_position_distribution_bar,
    build_selected_player_actions_bar,
)
from data_processing.analytics import split_single_season_anomalies
from data_processing.player_analytics import (
    build_combined_rankings_pool,
    compute_player_ranking,
    enrich_players,
    filter_players,
    get_player_page_meta,
    sort_players,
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
    return f"{int(value)}"


def _fmt_float(value: object, decimals: int = 2) -> str:
    if value is None or pd.isna(value):
        return "N/A"
    return f"{float(value):.{decimals}f}"


def _fmt_pct(value: object) -> str:
    if value is None or pd.isna(value):
        return "N/A"
    return f"{float(value):.1f}%"


def _build_profile_subtitle(row: dict[str, object]) -> str:
    parts: list[str] = []
    if pd.notna(row.get("position")):
        parts.append(str(row["position"]))
    if pd.notna(row.get("age")):
        parts.append(f"Age {int(row['age'])}")
    if pd.notna(row.get("nationality")):
        parts.append(str(row["nationality"]))
    if pd.notna(row.get("height")):
        parts.append(str(row["height"]))
    return " · ".join(parts) if parts else "Premier League Player"


def render(status: DataSourceStatus) -> None:
    """Render Player Analytics using saved local CSV snapshots."""
    cfg = status.api_settings
    datasets = load_all_processed_datasets(
        league_id=cfg.default_league_id,
        season=cfg.default_season,
    )
    metadata = load_metadata(
        league_id=cfg.default_league_id,
        season=cfg.default_season,
    )

    players_raw = datasets["players"]
    top_scorers_raw = datasets["top_scorers"]
    top_assists_raw = datasets["top_assists"]

    if players_raw.empty and top_scorers_raw.empty and top_assists_raw.empty:
        render_page_header(
            title="Player Analytics",
            subtitle="Explore individual player profiles, attacking/passing/defensive stats, and leaderboards.",
            section_group="Core  /  Individual Performance",
            status_label=status.summary_label,
            status_active=status.has_any_source,
        )
        render_empty_state(
            title="No player datasets available",
            message=(
                f"Run the ingestion pipeline to save players.csv, top_scorers.csv, and "
                f"top_assists.csv into {get_snapshot_dir(cfg.default_league_id, cfg.default_season)}."
            ),
        )
        return

    page_meta = get_player_page_meta(players_raw, metadata=metadata)
    league_name = page_meta["league_name"]
    season_label = page_meta["season_label"]
    pages_txt = (
        f"{page_meta['paging_current']} of {page_meta['paging_total']} API pages"
        if page_meta["paging_current"] and page_meta["paging_total"]
        else "partial paginated sample"
    )

    render_page_header(
        title="Player Analytics",
        subtitle=(
            f"Individual {league_name} {season_label} player statistics, profiles, and single-season leaderboards. "
            f"Full stat profiles cover {page_meta['retrieved_count']} retrieved records ({pages_txt})."
        ),
        section_group=f"Core  /  {league_name} {season_label}",
        status_label=f"{page_meta['retrieved_count']} Profiles Cached",
        status_active=True,
    )

    # Compact, honest data-coverage note
    st.markdown(
        '<div style="background:#F3F8F2;border:1px solid #E5EAE5;border-left:3px solid #2E8B57;'
        'border-radius:4px;padding:0.65rem 0.95rem;font-size:0.8rem;color:#4D5A4D;">'
        f'<strong style="color:#202820;">Coverage Notice:</strong> '
        f"The Player Explorer displays <strong>{page_meta['retrieved_count']} retrieved records</strong> "
        f"({pages_txt}) — not the full {league_name} database. Missing statistics are shown as "
        "<strong>N/A</strong>. League-wide Top Scorers and Top Assists leaderboards use dedicated API snapshots "
        "with anomalous &gt;38-appearance rows excluded."
        "</div>",
        unsafe_allow_html=True,
    )

    players = enrich_players(players_raw)

    # 1. Player Explorer
    render_section_heading(
        "Player Explorer",
        meta=f"Source: players.csv ({len(players)} retrieved records · {pages_txt})",
    )

    club_opts = ["All Clubs"] + sorted(players["team"].dropna().astype(str).unique().tolist())
    pos_opts = ["All Positions"] + sorted(players["position"].dropna().astype(str).unique().tolist())
    sort_map = {
        "Goals": "goals",
        "Assists": "assists",
        "Appearances": "appearances",
        "Minutes Played": "minutes",
    }

    c1, c2, c3, c4 = st.columns([1.25, 1.0, 1.0, 1.15], gap="medium")
    with c1:
        explorer_search = st.text_input(
            "Search player or club",
            placeholder="e.g. Partey",
            key="player_explorer_search",
        )
    with c2:
        explorer_club = st.selectbox("Club", options=club_opts, index=0, key="player_explorer_club")
    with c3:
        explorer_pos = st.selectbox("Position", options=pos_opts, index=0, key="player_explorer_pos")
    with c4:
        explorer_sort_label = st.selectbox(
            "Sort by",
            options=list(sort_map.keys()),
            index=0,
            key="player_explorer_sort",
        )

    active_col, count_col = st.columns([1.4, 2.6], gap="medium", vertical_alignment="center")
    with active_col:
        active_only = st.checkbox(
            "Hide players with 0 / N/A appearances",
            value=False,
            key="player_explorer_active_only",
        )
    with count_col:
        pass

    explorer_df = sort_players(
        filter_players(
            players,
            club=explorer_club,
            position=explorer_pos,
            search_query=explorer_search,
            active_only=active_only,
        ),
        sort_by=sort_map[explorer_sort_label],
    )

    with count_col:
        st.markdown(
            f'<div style="text-align:right;font-size:0.78rem;color:#4D5A4D;">'
            f"Showing <strong>{len(explorer_df)}</strong> of {len(players)} retrieved player profiles"
            f"</div>",
            unsafe_allow_html=True,
        )

    if not explorer_df.empty:
        exp_rows = [
            [
                render_player_cell_html(
                    player_name=str(r["player_name"]),
                    player_id=int(r["player_id"]) if pd.notna(r.get("player_id")) else None,
                    team_name=str(r["team"]) if pd.notna(r.get("team")) else None,
                    team_id=int(r["team_id"]) if pd.notna(r.get("team_id")) else None,
                    photo_size=32,
                ),
                str(r["position"]) if pd.notna(r.get("position")) else "N/A",
                _fmt_int(r.get("appearances")),
                _fmt_int(r.get("minutes")),
                f"__RAW__<strong>{_fmt_int(r.get('goals'))}</strong>",
                _fmt_int(r.get("assists")),
                _fmt_float(r.get("goals_per_appearance"), 2),
                _fmt_float(r.get("rating"), 2),
            ]
            for _, r in explorer_df.iterrows()
        ]
        render_clean_table(
            headers=["Player", "Position", "Apps", "Minutes", "Goals", "Assists", "G/App", "Rating"],
            rows=exp_rows,
            alignments=["left", "center", "right", "right", "right", "right", "right", "right"],
        )
    else:
        render_empty_state(
            title="No players match your filters",
            message="Adjust the search text, club, position, or appearances toggle.",
        )

    # 2. Selected Player Profile & Detailed Performance Analysis
    render_section_heading(
        "Player Profile & Performance Breakdown",
        meta="Select a player from the Explorer to view attacking, passing, and defensive metrics",
    )
    if not explorer_df.empty:
        # Default to first player with recorded appearances if available
        default_idx = 0
        for i, (_, r) in enumerate(explorer_df.iterrows()):
            if pd.notna(r.get("appearances")) and int(r["appearances"]) > 0:
                default_idx = i
                break

        prof_labels = [
            f"{r['player_name']} — {r['team']} ({r['position'] if pd.notna(r.get('position')) else 'N/A'})"
            for _, r in explorer_df.iterrows()
        ]
        chosen_label = st.selectbox(
            "Select player profile",
            options=prof_labels,
            index=default_idx,
            key="player_profile_select",
        )
        chosen_row = explorer_df.iloc[prof_labels.index(chosen_label)].to_dict()
        chosen_id = int(chosen_row["player_id"]) if pd.notna(chosen_row.get("player_id")) else None

        render_entity_profile_card(
            title=str(chosen_row["player_name"]),
            subtitle=_build_profile_subtitle(chosen_row),
            player_id=chosen_id,
            team_id=int(chosen_row["team_id"]) if pd.notna(chosen_row.get("team_id")) else None,
            team_name=str(chosen_row["team"]) if pd.notna(chosen_row.get("team")) else None,
            stats=[
                ("Apps", _fmt_int(chosen_row.get("appearances"))),
                ("Minutes", _fmt_int(chosen_row.get("minutes"))),
                ("Goals", _fmt_int(chosen_row.get("goals"))),
                ("Assists", _fmt_int(chosen_row.get("assists"))),
                ("Rating", _fmt_float(chosen_row.get("rating"), 2)),
            ],
        )

        render_vertical_spacer("sm")

        # 3-column organized breakdown: Attacking, Passing, Defensive
        b_atk, b_pas, b_def = st.columns(3, gap="medium")
        with b_atk:
            st.markdown(
                '<div class="fppa-subtable-head">'
                '<span class="fppa-subtable-title">Attacking</span>'
                '<span class="fppa-subtable-meta">Output</span>'
                "</div>",
                unsafe_allow_html=True,
            )
            render_clean_table(
                headers=["Metric", "Value"],
                rows=[
                    ["Goals", _fmt_int(chosen_row.get("goals"))],
                    ["Assists", _fmt_int(chosen_row.get("assists"))],
                    ["Shots", _fmt_int(chosen_row.get("shots"))],
                    ["Shots on Target", _fmt_int(chosen_row.get("shots_on_target"))],
                    ["Goals / Appearance", _fmt_float(chosen_row.get("goals_per_appearance"), 2)],
                    ["Goals / 90", _fmt_float(chosen_row.get("goals_per_90"), 2)],
                ],
                alignments=["left", "right"],
            )
        with b_pas:
            st.markdown(
                '<div class="fppa-subtable-head">'
                '<span class="fppa-subtable-title">Passing</span>'
                '<span class="fppa-subtable-meta">Distribution</span>'
                "</div>",
                unsafe_allow_html=True,
            )
            render_clean_table(
                headers=["Metric", "Value"],
                rows=[
                    ["Total Passes", _fmt_int(chosen_row.get("passes_total"))],
                    ["Key Passes", _fmt_int(chosen_row.get("key_passes"))],
                    ["Pass Accuracy", _fmt_pct(chosen_row.get("pass_completion_pct"))],
                    ["Assists / 90", _fmt_float(chosen_row.get("assists_per_90"), 2)],
                    ["Dribbles Completed", _fmt_int(chosen_row.get("dribbles_success"))],
                    ["Fouls Drawn", _fmt_int(chosen_row.get("fouls_drawn"))],
                ],
                alignments=["left", "right"],
            )
        with b_def:
            st.markdown(
                '<div class="fppa-subtable-head">'
                '<span class="fppa-subtable-title">Defensive</span>'
                '<span class="fppa-subtable-meta">Off-Ball</span>'
                "</div>",
                unsafe_allow_html=True,
            )
            render_clean_table(
                headers=["Metric", "Value"],
                rows=[
                    ["Tackles", _fmt_int(chosen_row.get("tackles"))],
                    ["Interceptions", _fmt_int(chosen_row.get("interceptions"))],
                    ["Blocks", _fmt_int(chosen_row.get("blocks"))],
                    ["Clearances", "N/A (not in API)"],
                    ["Duels Won", _fmt_int(chosen_row.get("duels_won"))],
                    ["Yellow / Red Cards", f"{_fmt_int(chosen_row.get('yellow_cards'))} / {_fmt_int(chosen_row.get('red_cards'))}"],
                ],
                alignments=["left", "right"],
            )

        render_vertical_spacer("sm")
        pc_left, pc_right = st.columns(2, gap="medium")
        with pc_left:
            with st.container(border=True):
                st.markdown(
                    '<div class="fppa-chart-frame-head">'
                    f'<span class="fppa-chart-frame-title">{chosen_row["player_name"]} Recorded Actions</span>'
                    '<span class="fppa-chart-frame-type">Available Stats</span>'
                    "</div>",
                    unsafe_allow_html=True,
                )
                action_fig = build_selected_player_actions_bar(chosen_row)
                if action_fig is not None:
                    render_plotly_chart(action_fig, key="player_selected_actions_bar")
                else:
                    render_empty_state(
                        title="No recorded actions available",
                        message="This player has no recorded attacking, passing, or defensive counts in players.csv.",
                    )

        with pc_right:
            with st.container(border=True):
                st.markdown(
                    '<div class="fppa-chart-frame-head">'
                    '<span class="fppa-chart-frame-title">Minutes Played vs. Goal Contributions</span>'
                    '<span class="fppa-chart-frame-type">Sample Scatter</span>'
                    "</div>",
                    unsafe_allow_html=True,
                )
                if players["goal_contributions"].notna().any():
                    render_plotly_chart(
                        build_minutes_vs_output_scatter(
                            players,
                            output_col="goal_contributions",
                            output_label="Goal Contributions (G+A)",
                            selected_player_id=chosen_id,
                        ),
                        key="player_mins_vs_ga_scatter",
                    )
                else:
                    render_empty_state(
                        title="Insufficient output data",
                        message="Goal contribution records are unavailable for plotting.",
                    )

    # 4. Player Rankings (with anomaly protection & transparent scope labeling)
    render_section_heading(
        "Player Rankings",
        meta="Single-season leaderboards (≤ 38 appearances) with position & club filters",
    )

    scorers_valid, scorers_flagged = split_single_season_anomalies(top_scorers_raw, max_appearances=38)
    assists_valid, assists_flagged = split_single_season_anomalies(top_assists_raw, max_appearances=38)
    combined_pool, all_flagged = build_combined_rankings_pool(
        players=players_raw,
        top_scorers=top_scorers_raw,
        top_assists=top_assists_raw,
        max_appearances=38,
    )

    leaderboard_configs = {
        "Top Goal Scorers": (
            enrich_players(scorers_valid),
            "goals",
            "Goals",
            0,
            "Source: top_scorers.csv (league leaderboard · >38-app anomalies excluded)",
        ),
        "Most Assists": (
            enrich_players(assists_valid),
            "assists",
            "Assists",
            0,
            "Source: top_assists.csv (league leaderboard)",
        ),
        "Highest Goal Contributions (G+A)": (
            combined_pool,
            "goal_contributions",
            "Goal Contributions (G+A)",
            1,
            "Source: deduplicated union of cached single-season snapshots",
        ),
        "Most Appearances": (
            players,
            "appearances",
            "Appearances",
            1,
            f"Source: players.csv ({len(players)}-player sample · {pages_txt})",
        ),
        "Most Minutes Played": (
            players,
            "minutes",
            "Minutes Played",
            1,
            f"Source: players.csv ({len(players)}-player sample · {pages_txt})",
        ),
        "Best Goals / Appearance": (
            combined_pool,
            "goals_per_appearance",
            "Goals / Appearance",
            5,
            "Source: cached single-season pool (min. 5 appearances)",
        ),
    }

    r1, r2, r3 = st.columns([1.5, 1.1, 1.1], gap="medium")
    with r1:
        selected_board = st.selectbox(
            "Leaderboard",
            options=list(leaderboard_configs.keys()),
            index=0,
            key="player_rank_board",
        )
    base_df, metric_col, metric_label, min_apps, source_note = leaderboard_configs[selected_board]

    rk_clubs = ["All Clubs"] + sorted(base_df["team"].dropna().astype(str).unique().tolist()) if not base_df.empty else ["All Clubs"]
    rk_pos = ["All Positions"] + sorted(base_df["position"].dropna().astype(str).unique().tolist()) if not base_df.empty else ["All Positions"]
    with r2:
        rk_club_filter = st.selectbox("Filter club", options=rk_clubs, index=0, key="player_rank_club")
    with r3:
        rk_pos_filter = st.selectbox("Filter position", options=rk_pos, index=0, key="player_rank_pos")

    st.caption(source_note)

    ranked_df = compute_player_ranking(
        base_df,
        metric=metric_col,
        club=rk_club_filter,
        position=rk_pos_filter,
        min_appearances=min_apps,
        limit=15,
    )

    if not ranked_df.empty:
        rk_left, rk_right = st.columns([1.1, 1.15], gap="medium")
        with rk_left:
            is_float = metric_col in ("goals_per_appearance", "goals_per_90", "assists_per_90")
            rk_rows = [
                [
                    render_rank_badge_html(idx, highlight_top=3),
                    render_player_cell_html(
                        player_name=str(r["player_name"]),
                        player_id=int(r["player_id"]) if pd.notna(r.get("player_id")) else None,
                        team_name=str(r["team"]) if pd.notna(r.get("team")) else None,
                        team_id=int(r["team_id"]) if pd.notna(r.get("team_id")) else None,
                        photo_size=30,
                    ),
                    str(r["position"]) if pd.notna(r.get("position")) else "N/A",
                    _fmt_int(r.get("appearances")),
                    f"__RAW__<strong>{_fmt_float(r.get(metric_col), 2) if is_float else _fmt_int(r.get(metric_col))}</strong>",
                ]
                for idx, (_, r) in enumerate(ranked_df.iterrows(), start=1)
            ]
            render_clean_table(
                headers=["#", "Player", "Pos", "Apps", metric_label],
                rows=rk_rows,
                alignments=["center", "left", "center", "right", "right"],
            )
        with rk_right:
            with st.container(border=True):
                st.markdown(
                    '<div class="fppa-chart-frame-head">'
                    f'<span class="fppa-chart-frame-title">{selected_board}</span>'
                    '<span class="fppa-chart-frame-type">Leaderboard</span>'
                    "</div>",
                    unsafe_allow_html=True,
                )
                render_plotly_chart(
                    build_player_ranking_bar(ranked_df, metric_col, metric_label),
                    key="player_ranking_bar_chart",
                )
    else:
        render_empty_state(
            title="No players match this ranking filter",
            message="Relax the club or position filter to view ranked players.",
        )

    # Disclose excluded >38-appearance anomalies transparently
    if not all_flagged.empty:
        unique_flagged = all_flagged.drop_duplicates(subset=["player_id"])
        render_vertical_spacer("sm")
        with st.expander(
            f"Data integrity note: {len(unique_flagged)} API-Football record(s) excluded (>38 appearances)"
        ):
            st.caption(
                "These raw rows from API-Football appear to aggregate multi-club or multi-season totals "
                "for transferred players and are excluded from single-season rankings."
            )
            render_clean_table(
                headers=["Player", "Apps", "Minutes", "Goals", "Assists", "Source"],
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
                        str(r.get("source_dataset", "—")),
                    ]
                    for _, r in unique_flagged.iterrows()
                ],
                alignments=["left", "right", "right", "right", "right", "center"],
            )

    # 5. Snapshot Composition Visual
    render_section_heading(
        "Retrieved Sample Composition",
        meta=f"Distribution of the {len(players)} cached profiles in players.csv",
    )
    with st.container(border=True):
        st.markdown(
            '<div class="fppa-chart-frame-head">'
            '<span class="fppa-chart-frame-title">Players Retrieved by Position</span>'
            f'<span class="fppa-chart-frame-type">{pages_txt}</span>'
            "</div>",
            unsafe_allow_html=True,
        )
        render_plotly_chart(
            build_position_distribution_bar(players),
            key="player_position_dist_chart",
        )

    render_vertical_spacer("md")
    st.caption(
        f"Data source: local processed CSV snapshots ({get_snapshot_dir(cfg.default_league_id, cfg.default_season).name}). "
        "Zero live API requests made. Unavailable metrics (xG, xA, clearances) are displayed as N/A or omitted — never as zero."
    )
