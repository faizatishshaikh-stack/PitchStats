"""3. Team Analytics — detailed single-club performance breakdown."""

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
from components.media import (
    render_entity_profile_card,
    render_form_pills_html,
    render_team_cell_html,
)
from components.team_charts import (
    build_team_home_away_chart,
    build_team_match_margin_bar,
    build_team_points_progression_chart,
    build_team_vs_league_chart,
)
from data_processing.storage import (
    get_snapshot_dir,
    load_all_processed_datasets,
)
from data_processing.team_analytics import (
    compute_team_detail,
    get_ordered_team_options,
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


def _build_profile_subtitle(profile: dict[str, object]) -> str:
    parts: list[str] = []
    if profile.get("venue_name"):
        city = f", {profile['venue_city']}" if profile.get("venue_city") else ""
        parts.append(f"{profile['venue_name']}{city}")
    if profile.get("venue_capacity"):
        parts.append(f"Capacity {int(profile['venue_capacity']):,}")
    if profile.get("founded"):
        parts.append(f"Founded {int(profile['founded'])}")
    if profile.get("code"):
        parts.append(str(profile["code"]))
    return " · ".join(parts) if parts else "Premier League Club"


def render(status: DataSourceStatus) -> None:
    """Render the Team Analytics page for any selected Premier League club."""
    cfg = status.api_settings
    datasets = load_all_processed_datasets(
        league_id=cfg.default_league_id,
        season=cfg.default_season,
    )
    standings = datasets["standings"]
    team_profiles = datasets["team_profiles"]
    fixtures = datasets["fixtures"]

    if standings.empty:
        render_page_header(
            title="Team Analytics",
            subtitle="Club-level season performance, attacking and defensive balance, home/away splits, and match history.",
            section_group="Core  /  Club Performance",
            status_label=status.summary_label,
            status_active=status.has_any_source,
        )
        render_empty_state(
            title="No team dataset snapshot available",
            message=(
                f"Run the ingestion pipeline to populate standings.csv, team_profiles.csv, "
                f"and fixtures.csv in {get_snapshot_dir(cfg.default_league_id, cfg.default_season)}."
            ),
        )
        return

    team_options = get_ordered_team_options(standings)
    labels = [f"#{rank}  {name}" for rank, name in team_options]
    label_to_team = {label: name for label, (_, name) in zip(labels, team_options)}

    render_page_header(
        title="Team Analytics",
        subtitle=(
            "Select any Premier League club to explore its full season record, attacking and defensive "
            "comparison against league average, venue splits, points progression, and match history."
        ),
        section_group="Core  /  Club Performance",
        status_label=f"{len(team_options)} Clubs Available",
        status_active=True,
    )

    sel_col, info_col = st.columns([1.6, 2.4], gap="medium", vertical_alignment="center")
    with sel_col:
        selected_label = st.selectbox(
            "Select club",
            options=labels,
            index=0,
            key="team_analytics_club_select",
        )
    selected_team = label_to_team[selected_label]

    detail = compute_team_detail(
        standings=standings,
        team_profiles=team_profiles,
        fixtures=fixtures,
        team_name=selected_team,
    )
    if not detail:
        render_empty_state(
            title="Selected club unavailable",
            message=f"Could not find standings data for '{selected_team}'.",
        )
        return

    st_row = detail["standing"]
    profile = detail["profile"]
    avgs = detail["league_avgs"]
    drv = detail["derived"]
    history: pd.DataFrame = detail["history"]
    league_avg_curve: pd.DataFrame = detail["league_avg_curve"]

    with info_col:
        st.markdown(
            f'<div style="text-align:right;font-size:0.78rem;color:#4D5A4D;">'
            f"{detail['league_name']} {detail['season_label']} &nbsp;·&nbsp; "
            f"Tier: <strong>{st_row.get('tier', '—')}</strong>"
            f"</div>",
            unsafe_allow_html=True,
        )

    render_vertical_spacer("sm")

    # 1. Team Profile Card (reuses shared entity profile header)
    mp = int(st_row["matches_played"]) if pd.notna(st_row.get("matches_played")) else 0
    w = int(st_row["wins"]) if pd.notna(st_row.get("wins")) else 0
    d = int(st_row["draws"]) if pd.notna(st_row.get("draws")) else 0
    l_val = int(st_row["losses"]) if pd.notna(st_row.get("losses")) else 0

    render_entity_profile_card(
        title=selected_team,
        subtitle=_build_profile_subtitle(profile),
        team_id=profile.get("team_id"),
        team_name=selected_team,
        stats=[
            ("Pos", f"#{_fmt_int(st_row.get('rank'))}"),
            ("MP", str(mp)),
            ("W–D–L", f"{w}–{d}–{l_val}"),
            ("Pts", _fmt_int(st_row.get("points"))),
            ("GD", _fmt_signed(st_row.get("goal_difference"))),
        ],
    )

    render_vertical_spacer("sm")

    # 2. Performance Overview (distinct, non-repeated metrics)
    gf = _fmt_int(st_row.get("goals_for"))
    ga = _fmt_int(st_row.get("goals_against"))
    gf_m = _fmt_float(st_row.get("gf_per_match"), 2)
    ga_m = _fmt_float(st_row.get("ga_per_match"), 2)
    cs_caption = (
        f"{drv['clean_sheet_pct']:.1f}% of matches · Failed to score: {drv['failed_to_score']}"
        if drv["clean_sheet_pct"] is not None
        else "From completed fixture records"
    )
    form_caption = (
        f"Longest unbeaten run: {drv['unbeaten_max']} matches"
        if drv["unbeaten_max"] is not None
        else "Last 5 league results"
    )

    render_kpi_row(
        [
            (
                "Goals (GF / GA)",
                f"{gf} / {ga}",
                f"{gf_m} scored · {ga_m} conceded per match",
            ),
            (
                "Win Percentage",
                f"{drv['win_pct']:.1f}%" if drv["win_pct"] is not None else None,
                f"Draw {drv['draw_pct']:.1f}% · Loss {drv['loss_pct']:.1f}% (avg win {avgs['avg_win_pct']:.1f}%)"
                if drv["draw_pct"] is not None
                else "Across completed matches",
            ),
            (
                "Clean Sheets",
                _fmt_int(drv["clean_sheets"]),
                cs_caption,
            ),
            (
                "Last 5 Points",
                f"{drv['recent_5_pts']} / 15" if drv["recent_5_pts"] is not None else None,
                form_caption,
            ),
        ]
    )

    if drv["recent_5_form"]:
        pills_raw = render_form_pills_html(drv["recent_5_form"]).removeprefix("__RAW__")
        h1_txt = f"{drv['first_half_pts']} pts" if drv["first_half_pts"] is not None else "—"
        h2_txt = f"{drv['second_half_pts']} pts" if drv["second_half_pts"] is not None else "—"
        st.markdown(
            '<div style="display:flex;align-items:center;justify-content:space-between;'
            'flex-wrap:wrap;gap:0.75rem;padding:0.65rem 1rem;margin-top:0.25rem;'
            'background:#F3F8F2;border:1px solid #E5EAE5;border-radius:4px;font-size:0.81rem;color:#4D5A4D;">'
            f'<div style="display:inline-flex;align-items:center;gap:0.6rem;">'
            f'<strong style="color:#202820;">Recent Form (Last 5):</strong>{pills_raw}</div>'
            f'<div><strong style="color:#202820;">1st Half:</strong> {h1_txt} &nbsp;·&nbsp; '
            f'<strong style="color:#202820;">2nd Half:</strong> {h2_txt} &nbsp;·&nbsp; '
            f'<strong style="color:#202820;">PPM:</strong> {_fmt_float(st_row.get("points_per_match"), 2)}</div>'
            "</div>",
            unsafe_allow_html=True,
        )

    # 3. Attacking & Defensive Analysis
    render_section_heading(
        "Attacking & Defensive Analysis",
        meta=f"{selected_team} benchmarked against the {len(team_options)}-club league average",
    )
    atk_left, atk_right = st.columns(2, gap="medium")
    with atk_left:
        with st.container(border=True):
            st.markdown(
                '<div class="fppa-chart-frame-head">'
                '<span class="fppa-chart-frame-title">Club vs. League Average</span>'
                '<span class="fppa-chart-frame-type">Benchmark</span>'
                "</div>",
                unsafe_allow_html=True,
            )
            basis_label = st.radio(
                "Comparison basis",
                options=["Per Match", "Season Totals"],
                horizontal=True,
                label_visibility="collapsed",
                key="team_vs_league_basis",
            )
            render_plotly_chart(
                build_team_vs_league_chart(
                    standing=st_row,
                    league_avgs=avgs,
                    basis="per_match" if basis_label == "Per Match" else "totals",
                ),
                key="team_vs_league_chart",
            )

    with atk_right:
        with st.container(border=True):
            st.markdown(
                '<div class="fppa-chart-frame-head">'
                '<span class="fppa-chart-frame-title">Match-by-Match Goal Margin</span>'
                '<span class="fppa-chart-frame-type">Results Timeline</span>'
                "</div>",
                unsafe_allow_html=True,
            )
            if not history.empty:
                st.caption("Green bars = wins, muted gray = defeats, baseline = draws.")
                render_plotly_chart(
                    build_team_match_margin_bar(history),
                    key="team_match_margin_chart",
                )
            else:
                render_empty_state(
                    title="No match results available",
                    message="Match history data is required for the goal-margin timeline.",
                )

    gf_diff = float(st_row["goals_for"]) - avgs["avg_gf"]
    ga_diff = float(st_row["goals_against"]) - avgs["avg_ga"]
    render_vertical_spacer("sm")
    render_clean_table(
        headers=["Attack vs. League Avg", "Defence vs. League Avg", "Biggest Win", "Heaviest Defeat"],
        rows=[
            [
                f"{gf_diff:+.1f} goals ({float(st_row['gf_per_match']) - avgs['avg_gf_m']:+.2f}/match)",
                f"{ga_diff:+.1f} goals ({float(st_row['ga_per_match']) - avgs['avg_ga_m']:+.2f}/match)",
                drv["biggest_win"],
                drv["heaviest_defeat"],
            ]
        ],
    )

    # 4. Home vs. Away Performance
    render_section_heading(
        "Home vs. Away Performance",
        meta="Venue-level split across completed league fixtures",
    )
    ha_left, ha_right = st.columns([1.05, 1.15], gap="medium")
    with ha_left:
        hw, hd, hl = int(st_row["home_wins"]), int(st_row["home_draws"]), int(st_row["home_losses"])
        aw, ad, al = int(st_row["away_wins"]), int(st_row["away_draws"]), int(st_row["away_losses"])
        h_gf, h_ga = int(st_row["home_goals_for"]), int(st_row["home_goals_against"])
        a_gf, a_ga = int(st_row["away_goals_for"]), int(st_row["away_goals_against"])
        h_pts, a_pts = int(st_row["home_points"]), int(st_row["away_points"])
        h_gd, a_gd = int(st_row["home_gd"]), int(st_row["away_gd"])

        render_clean_table(
            headers=["Metric", f"Home ({int(st_row['home_played'])})", f"Away ({int(st_row['away_played'])})", "Home − Away"],
            rows=[
                ["Record (W–D–L)", f"{hw}–{hd}–{hl}", f"{aw}–{ad}–{al}", f"{hw - aw:+d} wins"],
                ["Goals Scored", str(h_gf), str(a_gf), f"{h_gf - a_gf:+d}"],
                ["Goals Conceded", str(h_ga), str(a_ga), f"{h_ga - a_ga:+d}"],
                ["Goal Difference", f"{h_gd:+d}", f"{a_gd:+d}", f"{h_gd - a_gd:+d}"],
                ["__RAW__<strong>Points</strong>", f"__RAW__<strong>{h_pts}</strong>", f"__RAW__<strong>{a_pts}</strong>", f"{h_pts - a_pts:+d}"],
                ["Points / Match", _fmt_float(st_row.get("home_ppm"), 2), _fmt_float(st_row.get("away_ppm"), 2), f"{float(st_row['home_ppm']) - float(st_row['away_ppm']):+.2f}"],
            ],
            alignments=["left", "right", "right", "right"],
        )

    with ha_right:
        with st.container(border=True):
            st.markdown(
                '<div class="fppa-chart-frame-head">'
                '<span class="fppa-chart-frame-title">Venue Split Comparison</span>'
                '<span class="fppa-chart-frame-type">Home vs. Away</span>'
                "</div>",
                unsafe_allow_html=True,
            )
            ha_mode = st.radio(
                "Split metric",
                options=["Goals & Points", "W / D / L Record"],
                horizontal=True,
                label_visibility="collapsed",
                key="team_ha_mode",
            )
            render_plotly_chart(
                build_team_home_away_chart(
                    standing=st_row,
                    mode="scoring" if ha_mode == "Goals & Points" else "results",
                ),
                key="team_ha_chart",
            )

    # 5. Points Progression
    render_section_heading(
        "Points Progression",
        meta="Chronological cumulative points vs. 20-club Premier League average",
    )
    if not history.empty:
        with st.container(border=True):
            st.markdown(
                '<div class="fppa-chart-frame-head">'
                f'<span class="fppa-chart-frame-title">{selected_team} Cumulative Points Curve</span>'
                '<span class="fppa-chart-frame-type">38-Match Season</span>'
                "</div>",
                unsafe_allow_html=True,
            )
            render_plotly_chart(
                build_team_points_progression_chart(
                    history_df=history,
                    league_avg_curve=league_avg_curve,
                    team_name=selected_team,
                ),
                key="team_points_progression_chart",
            )
    else:
        render_empty_state(
            title="Match progression unavailable",
            message="Completed fixture records are required to derive cumulative points.",
        )

    # 6. Match History
    render_section_heading(
        "Match History",
        meta=f"{len(history)} completed league fixtures",
    )
    if not history.empty:
        mf_col1, mf_col2, mf_col3 = st.columns(3, gap="medium")
        with mf_col1:
            venue_filter = st.selectbox(
                "Venue",
                options=["All Venues", "Home", "Away"],
                index=0,
                key="team_match_venue_filter",
            )
        with mf_col2:
            result_filter = st.selectbox(
                "Result",
                options=["All Results", "Wins (W)", "Draws (D)", "Losses (L)"],
                index=0,
                key="team_match_result_filter",
            )
        with mf_col3:
            order_filter = st.selectbox(
                "Sort order",
                options=["Most Recent First", "Chronological (MD 1 → 38)"],
                index=0,
                key="team_match_order_filter",
            )

        filtered_hist = history.copy()
        if venue_filter != "All Venues":
            filtered_hist = filtered_hist[filtered_hist["venue"] == venue_filter]
        if result_filter == "Wins (W)":
            filtered_hist = filtered_hist[filtered_hist["result"] == "W"]
        elif result_filter == "Draws (D)":
            filtered_hist = filtered_hist[filtered_hist["result"] == "D"]
        elif result_filter == "Losses (L)":
            filtered_hist = filtered_hist[filtered_hist["result"] == "L"]

        if order_filter == "Most Recent First":
            filtered_hist = filtered_hist.sort_values("match_num", ascending=False)
        else:
            filtered_hist = filtered_hist.sort_values("match_num", ascending=True)

        if not filtered_hist.empty:
            hist_rows = [
                [
                    _fmt_int(r.get("matchday")),
                    str(r.get("date_label")),
                    str(r.get("venue")),
                    render_team_cell_html(
                        str(r.get("opponent")),
                        int(r["opponent_id"]) if pd.notna(r.get("opponent_id")) else None,
                        size=20,
                        bold=True,
                    ),
                    f"__RAW__<strong>{r.get('score_label')}</strong>",
                    render_form_pills_html(str(r.get("result"))),
                    _fmt_int(r.get("cumulative_points")),
                ]
                for _, r in filtered_hist.iterrows()
            ]
            render_clean_table(
                headers=["MD", "Date", "Venue", "Opponent", "Score", "Res", "Cum. Pts"],
                rows=hist_rows,
                alignments=["center", "left", "center", "left", "center", "center", "right"],
            )
        else:
            render_empty_state(
                title="No matches match the active filters",
                message="Change the Venue or Result filter to view more fixtures.",
            )
    else:
        render_empty_state(
            title="No match history found",
            message="No completed fixtures were found for this club in fixtures.csv.",
        )

    render_vertical_spacer("md")
    st.caption(
        f"Data source: local processed CSV snapshot ({get_snapshot_dir(cfg.default_league_id, cfg.default_season).name}). "
        "No live API requests made. Unavailable metrics (xG, xA) and partial squad player samples "
        "(only 2 of 57 API pages cached) are intentionally omitted from club totals."
    )
