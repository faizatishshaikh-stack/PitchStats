"""8. Data Insights — statistical relationships, patterns, and dynamic findings."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from components.cards import render_info_card, render_kpi_row
from components.charts import render_plotly_chart
from components.empty_states import render_empty_state
from components.insights_charts import (
    build_correlation_heatmap,
    build_halves_by_matchday_chart,
    build_regression_scatter,
    build_scoreline_frequency_bar,
)
from components.layout import (
    render_clean_table,
    render_page_header,
    render_section_heading,
    render_vertical_spacer,
)
from components.media import render_player_cell_html
from data_processing.insights import (
    build_all_insights,
    compute_linear_relationship,
)
from data_processing.storage import (
    get_snapshot_dir,
    load_all_processed_datasets,
    load_metadata,
)
from services.api_football import test_api_connection
from services.cache_manager import clear_all_data_caches
from services.data_service import DataSourceStatus


def _fmt_int(value: object) -> str:
    if value is None or pd.isna(value):
        return "N/A"
    return f"{int(round(float(value)))}"


def _fmt_float(value: object, decimals: int = 2) -> str:
    if value is None or pd.isna(value):
        return "N/A"
    return f"{float(value):.{decimals}f}"


def render(status: DataSourceStatus) -> None:
    """Render Data Insights focused on statistical findings and relationships."""
    cfg = status.api_settings
    datasets = load_all_processed_datasets(
        league_id=cfg.default_league_id,
        season=cfg.default_season,
    )
    metadata = load_metadata(
        league_id=cfg.default_league_id,
        season=cfg.default_season,
    )

    insights = build_all_insights(
        standings=datasets["standings"],
        fixtures=datasets["fixtures"],
        players=datasets["players"],
        top_scorers=datasets["top_scorers"],
        top_assists=datasets["top_assists"],
        metadata=metadata,
    )
    league_name = insights["league_name"]
    season_label = insights["season_label"]
    enriched_st = insights["enriched_standings"]
    matches_df = insights["matches_df"]
    pool_df = insights["pool_df"]
    corr_matrix = insights["corr_matrix"]
    key_rels = insights["key_relationships"]
    scorelines = insights["scorelines"]
    halves_trend = insights["halves_trend"]
    ha_summary = insights["home_advantage"]
    player_eff = insights["player_eff"]
    findings = insights["findings"]

    pages_txt = (
        f"{insights['paging_current']} of {insights['paging_total']} API pages"
        if insights["paging_current"] and insights["paging_total"]
        else "partial paginated sample"
    )

    render_page_header(
        title="Data Insights",
        subtitle=(
            f"Statistical relationships, scoring patterns, efficiency signals, and dynamically "
            f"generated findings from {league_name} {season_label} records."
        ),
        section_group=f"Platform  /  {league_name} {season_label}",
    )

    if enriched_st.empty and matches_df.empty and pool_df.empty:
        render_empty_state(
            title="No processed datasets available",
            message=(
                f"Run the ingestion pipeline to save CSV files into "
                f"{get_snapshot_dir(cfg.default_league_id, cfg.default_season)}."
            ),
        )
        return

    # 1. Automated Key Findings (dynamically calculated)
    if findings:
        render_section_heading(
            "Automated Key Findings",
            meta="Generated dynamically from actual season data — zero hardcoded claims",
        )
        for start in range(0, len(findings), 2):
            row_items = findings[start : start + 2]
            cols = st.columns(2, gap="medium")
            for col, item in zip(cols, row_items):
                with col:
                    render_info_card(
                        title=f"{item['group']} — {item['title']}",
                        body=item["body"],
                        tinted=(start // 2) % 2 == 1,
                    )
            if start + 2 < len(findings):
                render_vertical_spacer("sm")

    # 2. Team Performance Insights & Correlation Analysis
    if not enriched_st.empty:
        render_section_heading(
            "Team Performance Insights",
            meta=f"Linear relationships and correlations across all {len(enriched_st)} clubs",
        )
        gf_pts_rel = compute_linear_relationship(enriched_st, "goals_for", "points")
        ga_rank_rel = compute_linear_relationship(enriched_st, "goals_against", "rank")

        t1, t2 = st.columns(2, gap="medium")
        with t1:
            with st.container(border=True):
                st.markdown(
                    '<div class="fppa-chart-frame-head">'
                    '<span class="fppa-chart-frame-title">Goals Scored vs. League Points</span>'
                    '<span class="fppa-chart-frame-type">Regression</span>'
                    "</div>",
                    unsafe_allow_html=True,
                )
                render_plotly_chart(
                    build_regression_scatter(
                        enriched_st,
                        x_col="goals_for",
                        y_col="points",
                        x_label="Goals Scored (GF)",
                        y_label="League Points",
                        text_col="team",
                        rel=gf_pts_rel,
                        use_logos=True,
                    ),
                    key="insights_gf_pts_scatter",
                )
        with t2:
            with st.container(border=True):
                st.markdown(
                    '<div class="fppa-chart-frame-head">'
                    '<span class="fppa-chart-frame-title">Goals Conceded vs. Final Position</span>'
                    '<span class="fppa-chart-frame-type">Regression</span>'
                    "</div>",
                    unsafe_allow_html=True,
                )
                render_plotly_chart(
                    build_regression_scatter(
                        enriched_st,
                        x_col="goals_against",
                        y_col="rank",
                        x_label="Goals Conceded (GA)",
                        y_label="Final Position (1 = best)",
                        text_col="team",
                        rel=ga_rank_rel,
                        use_logos=True,
                        invert_y=True,
                    ),
                    key="insights_ga_rank_scatter",
                )

        render_vertical_spacer("sm")
        c_left, c_right = st.columns([1.05, 1.1], gap="medium")
        with c_left:
            if not corr_matrix.empty:
                with st.container(border=True):
                    st.markdown(
                        '<div class="fppa-chart-frame-head">'
                        '<span class="fppa-chart-frame-title">Team Metric Correlation Matrix</span>'
                        '<span class="fppa-chart-frame-type">Pearson r</span>'
                        "</div>",
                        unsafe_allow_html=True,
                    )
                    render_plotly_chart(
                        build_correlation_heatmap(corr_matrix),
                        key="insights_corr_heatmap",
                    )
        with c_right:
            st.markdown(
                '<div class="fppa-subtable-head">'
                '<span class="fppa-subtable-title">What These Correlations Mean</span>'
                '<span class="fppa-subtable-meta">r ∈ [−1, +1]</span>'
                "</div>",
                unsafe_allow_html=True,
            )
            if key_rels:
                render_clean_table(
                    headers=["Relationship", "r", "R²", "Strength & Interpretation"],
                    rows=[
                        [
                            r["pair"],
                            f"{r['r']:+.2f}",
                            f"{r['r2']:.2f}",
                            f"{r['strength']}. {r['meaning']}",
                        ]
                        for r in key_rels
                    ],
                    alignments=["left", "right", "right", "left"],
                )
            st.caption(
                "Correlation (r) measures the strength and direction of a linear relationship between "
                "two numerical variables across the 20 clubs. R² shows the share of linear variance explained; "
                "correlation does not establish causation."
            )

    # 3. Player Performance Insights
    if not pool_df.empty:
        render_section_heading(
            "Player Performance Insights",
            meta=f"Partial coverage ({len(pool_df)} unique single-season players · players.csv {pages_txt})",
        )
        p_left, p_right = st.columns([1.05, 1.15], gap="medium")
        with p_left:
            with st.container(border=True):
                st.markdown(
                    '<div class="fppa-chart-frame-head">'
                    '<span class="fppa-chart-frame-title">Appearances vs. Goals Scored</span>'
                    '<span class="fppa-chart-frame-type">Regression</span>'
                    "</div>",
                    unsafe_allow_html=True,
                )
                render_plotly_chart(
                    build_regression_scatter(
                        pool_df,
                        x_col="appearances",
                        y_col="goals",
                        x_label="Appearances",
                        y_label="Goals Scored",
                        text_col="player_name",
                        rel=insights["apps_goals_rel"],
                        use_logos=False,
                        height_px=360,
                    ),
                    key="insights_apps_goals_scatter",
                )
        with p_right:
            st.markdown(
                '<div class="fppa-subtable-head">'
                '<span class="fppa-subtable-title">Highest Scoring Efficiency</span>'
                '<span class="fppa-subtable-meta">Min. 10 Apps · Ranked by G/90</span>'
                "</div>",
                unsafe_allow_html=True,
            )
            if not player_eff.empty:
                render_clean_table(
                    headers=["Player", "Apps", "Goals", "G/App", "G/90", "Below Median Apps"],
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
                            _fmt_int(r.get("goals")),
                            _fmt_float(r.get("goals_per_appearance"), 2),
                            f"__RAW__<strong>{_fmt_float(r.get('goals_per_90'), 2)}</strong>",
                            "Yes" if r.get("fewer_apps_flag") else "No",
                        ]
                        for _, r in player_eff.iterrows()
                    ],
                    alignments=["left", "right", "right", "right", "right", "center"],
                )
            st.caption(
                f"Covers {len(pool_df)} single-season players merged from cached leaderboards and "
                f"players.csv ({pages_txt}). Anomalous >38-appearance rows are excluded."
            )

    # 4. Match Insights
    if not matches_df.empty:
        render_section_heading(
            "Match Insights",
            meta=f"Home advantage, exact scorelines, and half-by-half trends across {len(matches_df)} matches",
        )
        outcomes = ha_summary["outcomes"]
        halves = ha_summary["halves"]
        top_sc = scorelines.iloc[0]["scoreline"] if not scorelines.empty else "—"
        top_sc_pct = f"{scorelines.iloc[0]['pct']:.1f}% of matches" if not scorelines.empty else "—"

        render_kpi_row(
            [
                (
                    "Home Goal Share",
                    f"{ha_summary['home_goal_share_pct']:.1f}%" if ha_summary.get("home_goal_share_pct") is not None else None,
                    f"Avg {ha_summary['avg_home_g']:.2f} home vs {ha_summary['avg_away_g']:.2f} away/match",
                ),
                (
                    "Home Win Advantage",
                    f"{outcomes['home_pct']:.1f}% vs {outcomes['away_pct']:.1f}%",
                    f"{outcomes['home_wins']} home wins · {outcomes['away_wins']} away wins · {outcomes['draws']} draws",
                ),
                (
                    "1st vs 2nd Half Goals",
                    f"{halves['first_half']} / {halves['second_half']}" if halves["first_half"] is not None else None,
                    f"{halves['second_half'] - halves['first_half']:+d} goals in second halves"
                    if halves["first_half"] is not None
                    else "Half-time splits unavailable",
                ),
                (
                    "Most Common Scoreline",
                    top_sc,
                    top_sc_pct,
                ),
            ]
        )

        render_vertical_spacer("sm")
        m1, m2 = st.columns(2, gap="medium")
        with m1:
            with st.container(border=True):
                st.markdown(
                    '<div class="fppa-chart-frame-head">'
                    '<span class="fppa-chart-frame-title">Most Common Match Scorelines</span>'
                    '<span class="fppa-chart-frame-type">Top 12 Exact</span>'
                    "</div>",
                    unsafe_allow_html=True,
                )
                if not scorelines.empty:
                    render_plotly_chart(
                        build_scoreline_frequency_bar(scorelines),
                        key="insights_scoreline_bar",
                    )
        with m2:
            with st.container(border=True):
                st.markdown(
                    '<div class="fppa-chart-frame-head">'
                    '<span class="fppa-chart-frame-title">1st-Half vs. 2nd-Half Goals by Matchday</span>'
                    '<span class="fppa-chart-frame-type">Trendline</span>'
                    "</div>",
                    unsafe_allow_html=True,
                )
                if not halves_trend.empty:
                    render_plotly_chart(
                        build_halves_by_matchday_chart(halves_trend),
                        key="insights_halves_md_chart",
                    )

    # Discreet maintenance tools kept collapsed so the page stays focused on analytics
    render_vertical_spacer("md")
    with st.expander("Data Maintenance & Cache Controls"):
        mc1, mc2, mc3 = st.columns([1.2, 1.2, 2.6], gap="medium", vertical_alignment="center")
        with mc1:
            if st.button("Test API Connection", key="btn_test_api", use_container_width=True):
                with st.spinner("Checking /status endpoint..."):
                    check = test_api_connection()
                if check.ok:
                    quota_msg = ""
                    if check.rate_limit and check.rate_limit.remaining is not None:
                        quota_msg = f" Remaining: {check.rate_limit.remaining}/{check.rate_limit.limit}."
                    st.success(f"Connection succeeded.{quota_msg}")
                else:
                    st.warning(check.error or "Connection check failed.")
        with mc2:
            if st.button("Clear Data Cache", key="btn_clear_cache", use_container_width=True):
                clear_all_data_caches()
                st.success("All cached entries cleared.")
        with mc3:
            st.caption(
                f"Local files in data/raw/: {len(status.local_files)}. "
                "Testing calls /status on demand only; all charts read saved CSVs."
            )

    st.caption(
        f"Insights computed from local {league_name} {season_label} CSV records. "
        "Expected metrics (xG, xA) and clearances are unavailable in standard API-Football responses and are excluded."
    )
