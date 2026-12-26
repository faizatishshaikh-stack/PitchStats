"""5. League Insights — deep Premier League analysis across all 20 clubs."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from components.cards import render_kpi_row
from components.charts import render_plotly_chart
from components.empty_states import render_empty_state
from components.layout import (
    render_clean_table,
    render_page_header,
    render_section_heading,
    render_vertical_spacer,
)
from components.league_charts import (
    build_attack_defence_per_match_scatter,
    build_gf_ga_grouped_bar,
    build_half_season_dumbbell,
    build_home_away_diff_bar,
    build_home_away_grouped_bar,
    build_match_goals_histogram,
    build_matchday_home_away_stacked_bar,
)
from components.media import (
    render_form_pills_html,
    render_highlight_card,
    render_rank_badge_html,
    render_team_cell_html,
    team_logo_img_html,
)
from data_processing.league_analytics import (
    build_enriched_standings,
    compute_form_and_consistency,
    compute_league_findings,
    compute_league_summary_stats,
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


def _fmt_signed(value: object) -> str:
    if value is None or pd.isna(value):
        return "—"
    return f"{int(value):+d}"


def _fmt_float(value: object, decimals: int = 2) -> str:
    if value is None or pd.isna(value):
        return "—"
    return f"{float(value):.{decimals}f}"


def _row_tier_class(tier: object) -> str:
    label = str(tier)
    if label == "Top 4":
        return "fppa-row--top4"
    if label == "Relegation":
        return "fppa-row--relegation"
    return ""


def _build_full_standings_table(df: pd.DataFrame) -> tuple[list[list[str]], list[str]]:
    rows: list[list[str]] = []
    row_classes: list[str] = []
    for _, r in df.iterrows():
        rank_val = int(r["rank"]) if pd.notna(r.get("rank")) else None
        team_name = str(r.get("team")) if pd.notna(r.get("team")) else "—"
        team_id = int(r["team_id"]) if pd.notna(r.get("team_id")) else None
        form_str = str(r.get("form")) if pd.notna(r.get("form")) else None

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
                _fmt_signed(r.get("goal_difference")),
                _fmt_float(r.get("gf_per_match"), 2),
                _fmt_float(r.get("ga_per_match"), 2),
                f"__RAW__<strong>{_fmt_int(r.get('points'))}</strong>",
                _fmt_float(r.get("points_per_match"), 2),
                render_form_pills_html(form_str),
            ]
        )
        row_classes.append(_row_tier_class(r.get("tier")))
    return rows, row_classes


def _build_leader_rows(
    df: pd.DataFrame,
    total_col: str,
    rate_col: str,
) -> list[list[str]]:
    rows: list[list[str]] = []
    for idx, (_, r) in enumerate(df.iterrows(), start=1):
        team_name = str(r.get("team"))
        team_id = int(r["team_id"]) if pd.notna(r.get("team_id")) else None
        rows.append(
            [
                render_rank_badge_html(idx, highlight_top=1),
                render_team_cell_html(team_name, team_id, size=20, bold=True),
                _fmt_int(r.get(total_col)),
                _fmt_float(r.get(rate_col), 2),
                _fmt_signed(r.get("goal_difference")),
            ]
        )
    return rows


def render(status: DataSourceStatus) -> None:
    """Render the League Insights page using local processed CSV snapshots."""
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
    fixtures = datasets["fixtures"]

    if standings.empty:
        render_page_header(
            title="League Insights",
            subtitle="Detailed league table, attacking/defensive balance, home vs. away splits, and team consistency.",
            section_group="Competitions  /  League Context",
            status_label=status.summary_label,
            status_active=status.has_any_source,
        )
        render_empty_state(
            title="No league standings snapshot available",
            message=(
                f"Run the ingestion pipeline to save standings.csv and fixtures.csv into "
                f"{get_snapshot_dir(cfg.default_league_id, cfg.default_season)}."
            ),
        )
        return

    summary = compute_league_summary_stats(
        standings=standings,
        team_profiles=team_profiles,
        players=players,
        fixtures=fixtures,
        metadata=metadata,
    )
    enriched = build_enriched_standings(standings)
    consistency_df = compute_form_and_consistency(fixtures, standings)
    findings = compute_league_findings(enriched, consistency_df)

    league_name = summary["league_name"]
    season_label = summary["season_label"]
    team_id_to_name = {
        int(r["team_id"]): str(r["team"])
        for _, r in enriched.iterrows()
        if pd.notna(r.get("team_id")) and pd.notna(r.get("team"))
    }

    render_page_header(
        title="League Insights",
        subtitle=(
            f"Comprehensive {league_name} {season_label} analysis covering all {len(enriched)} clubs — "
            "standings, attacking & defensive efficiency, home/away splits, form consistency, and key findings."
        ),
        section_group=f"Competitions  /  {league_name} {season_label}",
        status_label=f"{len(enriched)} Clubs Loaded",
        status_active=True,
    )

    # Compact League Statistics Strip (4 core metrics)
    render_kpi_row(
        [
            (
                "Total League Goals",
                f"{summary['total_goals']:,}" if summary["total_goals"] is not None else None,
                f"Home {summary['home_goals']} · Away {summary['away_goals']}",
            ),
            (
                "Avg Goals / Match",
                f"{summary['avg_goals_per_match']:.2f}" if summary["avg_goals_per_match"] is not None else None,
                f"Across {summary['matches_played']} completed matches",
            ),
            (
                "Result Distribution",
                f"{summary['home_wins']}H · {summary['away_wins']}A · {summary['draws']}D",
                f"{summary['home_win_pct']:.1f}% home · {summary['away_win_pct']:.1f}% away · {summary['draw_pct']:.1f}% draw",
            ),
            (
                "Strongest Attack / Defence",
                (
                    f"{summary['highest_scorer_team'][1]} GF / {summary['lowest_conceded_team'][1]} GA"
                    if summary["highest_scorer_team"] and summary["lowest_conceded_team"]
                    else None
                ),
                (
                    f"{summary['highest_scorer_team'][0]} · {summary['lowest_conceded_team'][0]}"
                    if summary["highest_scorer_team"] and summary["lowest_conceded_team"]
                    else "From verified standings"
                ),
            ),
        ]
    )

    # 1. Complete League Standings (sortable & filterable)
    render_section_heading(
        "Complete League Standings",
        meta=f"{len(enriched)} clubs · Filter & sort by tier, metric, or club",
    )
    f_col1, f_col2, f_col3 = st.columns([1.15, 1.35, 1.5], gap="medium")
    with f_col1:
        tier_filter = st.selectbox(
            "League tier",
            options=["All Clubs", "Top 4", "Mid-Table", "Relegation"],
            index=0,
            key="league_tier_filter",
        )
    with f_col2:
        sort_options = {
            "Position (Rank)": ("rank", True),
            "Points": ("points", False),
            "Goal Difference": ("goal_difference", False),
            "Goals Scored (GF)": ("goals_for", False),
            "Goals Conceded (GA)": ("goals_against", True),
            "Home Points": ("home_points", False),
            "Away Points": ("away_points", False),
        }
        sort_label = st.selectbox(
            "Sort by",
            options=list(sort_options.keys()),
            index=0,
            key="league_standings_sort",
        )
    with f_col3:
        search_query = st.text_input(
            "Search club",
            placeholder="Type a club name...",
            key="league_club_search",
        )

    filtered = enriched.copy()
    if tier_filter != "All Clubs":
        filtered = filtered[filtered["tier"] == tier_filter]
    if search_query.strip():
        needle = search_query.strip().lower()
        filtered = filtered[filtered["team"].astype(str).str.lower().str.contains(needle, na=False)]

    sort_col, ascending = sort_options[sort_label]
    filtered = filtered.sort_values(
        [sort_col, "goal_difference", "rank"],
        ascending=[ascending, False, True],
        na_position="last",
    )

    if not filtered.empty:
        rows, row_classes = _build_full_standings_table(filtered)
        render_clean_table(
            headers=["Pos", "Club", "MP", "W", "D", "L", "GF", "GA", "GD", "GF/M", "GA/M", "Pts", "PPM", "Form"],
            rows=rows,
            alignments=[
                "center", "left", "right", "right", "right", "right",
                "right", "right", "right", "right", "right", "right", "right", "center",
            ],
            row_classes=row_classes,
        )
        st.markdown(
            '<div class="fppa-tier-legend">'
            '<span class="fppa-tier-legend-item">'
            '<span class="fppa-tier-bar fppa-tier-bar--top4"></span>Top 4 (Champions League places)</span>'
            '<span class="fppa-tier-legend-item">'
            '<span class="fppa-tier-bar fppa-tier-bar--rel"></span>Relegation zone (18th–20th)</span>'
            "</div>",
            unsafe_allow_html=True,
        )
    else:
        render_empty_state(
            title="No clubs match the selected filter",
            message="Adjust the tier filter or clear the club search box to view standings.",
        )

    # 2. Attacking & Defensive Analysis
    render_section_heading(
        "Attacking & Defensive Analysis",
        meta="Per-match efficiency and goals scored vs. conceded across all 20 clubs",
    )
    atk_left, atk_right = st.columns(2, gap="medium")
    with atk_left:
        with st.container(border=True):
            st.markdown(
                '<div class="fppa-chart-frame-head">'
                '<span class="fppa-chart-frame-title">Goals Scored vs. Conceded per Match</span>'
                '<span class="fppa-chart-frame-type">Club Emblems</span>'
                "</div>",
                unsafe_allow_html=True,
            )
            render_plotly_chart(
                build_attack_defence_per_match_scatter(enriched),
                key="league_atk_def_scatter",
            )
    with atk_right:
        with st.container(border=True):
            st.markdown(
                '<div class="fppa-chart-frame-head">'
                '<span class="fppa-chart-frame-title">Goals For vs. Against by Club</span>'
                '<span class="fppa-chart-frame-type">Grouped Bar</span>'
                "</div>",
                unsafe_allow_html=True,
            )
            gf_ga_sort = st.radio(
                "Order clubs by",
                options=["Goal Difference", "Goals For", "Goals Against"],
                horizontal=True,
                label_visibility="collapsed",
                key="league_gf_ga_sort",
            )
            sort_key_map = {
                "Goal Difference": "goal_difference",
                "Goals For": "goals_for",
                "Goals Against": "goals_against",
            }
            render_plotly_chart(
                build_gf_ga_grouped_bar(enriched, sort_col=sort_key_map[gf_ga_sort]),
                key="league_gf_ga_bar",
            )

    render_vertical_spacer("sm")
    lead_atk_col, lead_def_col = st.columns(2, gap="medium")
    with lead_atk_col:
        st.markdown(
            '<div class="fppa-subtable-head">'
            '<span class="fppa-subtable-title">Strongest Attacks</span>'
            '<span class="fppa-subtable-meta">Top 5 · Goals For</span>'
            "</div>",
            unsafe_allow_html=True,
        )
        top_atk = enriched.sort_values(["goals_for", "goal_difference"], ascending=[False, False]).head(5)
        render_clean_table(
            headers=["#", "Club", "GF", "GF/M", "GD"],
            rows=_build_leader_rows(top_atk, "goals_for", "gf_per_match"),
            alignments=["center", "left", "right", "right", "right"],
        )
    with lead_def_col:
        st.markdown(
            '<div class="fppa-subtable-head">'
            '<span class="fppa-subtable-title">Strongest Defences</span>'
            '<span class="fppa-subtable-meta">Top 5 · Fewest Conceded</span>'
            "</div>",
            unsafe_allow_html=True,
        )
        top_def = enriched.sort_values(["goals_against", "goal_difference"], ascending=[True, False]).head(5)
        render_clean_table(
            headers=["#", "Club", "GA", "GA/M", "GD"],
            rows=_build_leader_rows(top_def, "goals_against", "ga_per_match"),
            alignments=["center", "left", "right", "right", "right"],
        )

    # 3. Home vs. Away Performance
    render_section_heading(
        "Home vs. Away Performance",
        meta="Split points, wins, and goals across home and away fixtures",
    )
    ha_left, ha_right = st.columns([1.35, 1.0], gap="medium")
    with ha_left:
        with st.container(border=True):
            st.markdown(
                '<div class="fppa-chart-frame-head">'
                '<span class="fppa-chart-frame-title">Home vs. Away Comparison</span>'
                '<span class="fppa-chart-frame-type">Venue Split</span>'
                "</div>",
                unsafe_allow_html=True,
            )
            ha_metric = st.radio(
                "Venue metric",
                options=["Points", "Wins", "Goals"],
                horizontal=True,
                label_visibility="collapsed",
                key="league_ha_metric",
            )
            render_plotly_chart(
                build_home_away_grouped_bar(enriched, metric=ha_metric.lower()),
                key="league_ha_grouped_bar",
            )
    with ha_right:
        with st.container(border=True):
            st.markdown(
                '<div class="fppa-chart-frame-head">'
                '<span class="fppa-chart-frame-title">Home − Away Points Gap</span>'
                '<span class="fppa-chart-frame-type">Home Advantage</span>'
                "</div>",
                unsafe_allow_html=True,
            )
            render_plotly_chart(
                build_home_away_diff_bar(enriched),
                key="league_ha_diff_bar",
            )

    with st.expander("View full 20-club Home vs. Away split table"):
        ha_table_rows = []
        ha_classes = []
        for _, r in enriched.iterrows():
            ha_table_rows.append(
                [
                    render_rank_badge_html(int(r["rank"]), highlight_top=4),
                    render_team_cell_html(
                        str(r["team"]),
                        int(r["team_id"]) if pd.notna(r.get("team_id")) else None,
                        size=20,
                        bold=True,
                    ),
                    _fmt_int(r.get("home_wins")),
                    _fmt_int(r.get("home_goals_for")),
                    _fmt_int(r.get("home_goals_against")),
                    f"__RAW__<strong>{_fmt_int(r.get('home_points'))}</strong>",
                    _fmt_int(r.get("away_wins")),
                    _fmt_int(r.get("away_goals_for")),
                    _fmt_int(r.get("away_goals_against")),
                    f"__RAW__<strong>{_fmt_int(r.get('away_points'))}</strong>",
                    _fmt_signed(r.get("home_minus_away_pts")),
                ]
            )
            ha_classes.append(_row_tier_class(r.get("tier")))
        render_clean_table(
            headers=["Pos", "Club", "H W", "H GF", "H GA", "H Pts", "A W", "A GF", "A GA", "A Pts", "H−A Pts"],
            rows=ha_table_rows,
            alignments=["center", "left", "right", "right", "right", "right", "right", "right", "right", "right", "right"],
            row_classes=ha_classes,
        )

    # 4. Team Form & Consistency Analysis
    render_section_heading(
        "Team Form & Consistency Analysis",
        meta="Calculated from all 380 completed fixture results",
    )
    if not consistency_df.empty:
        form_left, form_right = st.columns([1.25, 1.0], gap="medium")
        with form_left:
            form_sort = st.radio(
                "Order form table by",
                options=["League Rank", "Last 5 Points", "Unbeaten Run", "2nd-Half Swing"],
                horizontal=True,
                label_visibility="collapsed",
                key="league_form_sort",
            )
            sort_map_form = {
                "League Rank": ("rank", True),
                "Last 5 Points": ("last_5_pts", False),
                "Unbeaten Run": ("unbeaten_max", False),
                "2nd-Half Swing": ("pts_swing", False),
            }
            f_col, f_asc = sort_map_form[form_sort]
            ordered_form = consistency_df.sort_values(
                [f_col, "rank"], ascending=[f_asc, True], na_position="last"
            )
            form_rows = []
            for _, r in ordered_form.iterrows():
                form_rows.append(
                    [
                        render_team_cell_html(
                            str(r["team"]),
                            int(r["team_id"]) if pd.notna(r.get("team_id")) else None,
                            size=20,
                            bold=True,
                        ),
                        render_form_pills_html(str(r.get("recent_5_form"))),
                        _fmt_int(r.get("last_5_pts")),
                        _fmt_int(r.get("last_10_pts")),
                        _fmt_int(r.get("unbeaten_max")),
                        _fmt_int(r.get("clean_sheets")),
                        _fmt_signed(r.get("pts_swing")),
                    ]
                )
            render_clean_table(
                headers=["Club", "Last 5", "L5 Pts", "L10 Pts", "Unbeaten", "CS", "H2−H1"],
                rows=form_rows,
                alignments=["left", "center", "right", "right", "right", "right", "right"],
            )
            st.caption(
                "Unbeaten = longest consecutive run without defeat. H2−H1 = points earned in matchdays 20–38 minus matchdays 1–19."
            )
        with form_right:
            with st.container(border=True):
                st.markdown(
                    '<div class="fppa-chart-frame-head">'
                    '<span class="fppa-chart-frame-title">1st Half vs. 2nd Half Points</span>'
                    '<span class="fppa-chart-frame-type">Consistency</span>'
                    "</div>",
                    unsafe_allow_html=True,
                )
                render_plotly_chart(
                    build_half_season_dumbbell(consistency_df),
                    key="league_half_season_dumbbell",
                )
    else:
        render_empty_state(
            title="Fixture-level form data unavailable",
            message="Load completed fixture records in fixtures.csv to calculate team consistency metrics.",
        )

    # 5. League Scoring Distribution
    render_section_heading(
        "League Goal Distribution",
        meta="Match-level goal counts and home vs. away scoring across matchdays",
    )
    dist_left, dist_right = st.columns(2, gap="medium")
    with dist_left:
        with st.container(border=True):
            st.markdown(
                '<div class="fppa-chart-frame-head">'
                '<span class="fppa-chart-frame-title">Total Goals per Match Distribution</span>'
                '<span class="fppa-chart-frame-type">380 Fixtures</span>'
                "</div>",
                unsafe_allow_html=True,
            )
            if not summary["goals_distribution"].empty:
                render_plotly_chart(
                    build_match_goals_histogram(summary["goals_distribution"]),
                    key="league_goals_histogram",
                )
    with dist_right:
        with st.container(border=True):
            st.markdown(
                '<div class="fppa-chart-frame-head">'
                '<span class="fppa-chart-frame-title">Home vs. Away Goals by Matchday</span>'
                '<span class="fppa-chart-frame-type">Stacked Bar</span>'
                "</div>",
                unsafe_allow_html=True,
            )
            if not summary["matchday_trend"].empty:
                render_plotly_chart(
                    build_matchday_home_away_stacked_bar(summary["matchday_trend"]),
                    key="league_matchday_stacked",
                )

    # 6. Analytical Findings
    if findings:
        render_section_heading(
            "Key Analytical Findings",
            meta="Data-backed observations derived strictly from verified season records",
        )
        for start in range(0, len(findings), 2):
            row_items = findings[start : start + 2]
            cols = st.columns(2, gap="medium")
            for col, item in zip(cols, row_items):
                with col:
                    media = "".join(
                        team_logo_img_html(tid, team_id_to_name.get(tid, ""), size=26)
                        for tid in item.get("team_ids", [])[:2]
                    )
                    render_highlight_card(
                        label=item["category"],
                        value=item["headline"],
                        detail=item["detail"],
                        media_html=media,
                        tinted=(start // 2) % 2 == 1,
                    )
            if start + 2 < len(findings):
                render_vertical_spacer("sm")

    render_vertical_spacer("md")
    st.caption(
        f"Data source: local processed CSV snapshot ({get_snapshot_dir(cfg.default_league_id, cfg.default_season).name}). "
        "Zero live API requests made. Expected metrics (xG, xA) are unavailable in standard API-Football responses and are intentionally omitted."
    )
