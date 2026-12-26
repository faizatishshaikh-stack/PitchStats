"""7. Match Analysis — fixture explorer, match details, and match-level charts."""

from __future__ import annotations

from html import escape

import pandas as pd
import streamlit as st

from components.cards import render_info_card
from components.charts import build_scoring_trend_chart, render_plotly_chart
from components.empty_states import render_empty_state
from components.layout import (
    render_clean_table,
    render_page_header,
    render_section_heading,
    render_vertical_spacer,
)
from components.league_charts import build_match_goals_histogram
from components.match_charts import (
    build_highest_scoring_matches_bar,
    build_match_outcomes_bar,
    build_match_vs_season_avg_chart,
    build_selected_match_halves_chart,
)
from components.media import render_team_cell_html, team_logo_img_html
from data_processing.match_analytics import (
    compute_goals_distribution,
    compute_halves_summary,
    compute_result_outcome_counts,
    enrich_matches,
    filter_matches,
    get_highest_scoring_matches,
    get_match_analysis_meta,
    get_match_details,
)
from data_processing.storage import get_snapshot_dir, load_all_processed_datasets
from services.data_service import DataSourceStatus


def _fmt_int(value: object) -> str:
    if value is None or pd.isna(value):
        return "—"
    return f"{int(value)}"


def _fmt_float(value: object, decimals: int = 2) -> str:
    if value is None or pd.isna(value):
        return "—"
    return f"{float(value):.{decimals}f}"


def _render_scoreboard_banner(match_row: dict[str, object]) -> None:
    """Render a clean editorial scoreboard strictly in white and green."""
    home_name = str(match_row["home_team"])
    away_name = str(match_row["away_team"])
    home_id = int(match_row["home_team_id"]) if pd.notna(match_row.get("home_team_id")) else None
    away_id = int(match_row["away_team_id"]) if pd.notna(match_row.get("away_team_id")) else None
    hg = int(match_row["home_goals"])
    ag = int(match_row["away_goals"])
    result_label = str(match_row["result_label"])

    ht_txt = ""
    if pd.notna(match_row.get("halftime_home")) and pd.notna(match_row.get("halftime_away")):
        ht_txt = f"HT {int(match_row['halftime_home'])} – {int(match_row['halftime_away'])}"

    meta_parts: list[str] = []
    if pd.notna(match_row.get("matchday")):
        meta_parts.append(f"Matchday {int(match_row['matchday'])}")
    meta_parts.append(str(match_row.get("date_label", "—")))
    if pd.notna(match_row.get("venue")):
        city = f", {match_row['venue_city']}" if pd.notna(match_row.get("venue_city")) else ""
        meta_parts.append(f"{match_row['venue']}{city}")
    if pd.notna(match_row.get("referee")):
        meta_parts.append(f"Ref: {match_row['referee']}")

    home_logo = team_logo_img_html(home_id, home_name, size=48)
    away_logo = team_logo_img_html(away_id, away_name, size=48)

    html = (
        '<div style="background:#F3F8F2;border:1px solid #E5EAE5;border-top:3px solid #176B3A;'
        'border-radius:4px;padding:1.3rem 1.5rem;margin:0.35rem 0 0.9rem 0;">'
        '<div style="display:flex;align-items:center;justify-content:space-between;gap:1.25rem;flex-wrap:wrap;">'
        # Home club
        '<div style="flex:1 1 200px;display:flex;align-items:center;justify-content:flex-end;gap:0.85rem;text-align:right;">'
        f'<div><div style="font-size:1.12rem;font-weight:700;color:#202820;line-height:1.2;">{escape(home_name)}</div>'
        '<div style="font-size:0.72rem;font-weight:600;text-transform:uppercase;letter-spacing:0.06em;color:#4D5A4D;margin-top:0.15rem;">Home</div></div>'
        f"{home_logo}"
        "</div>"
        # Center score
        '<div style="flex:0 0 auto;text-align:center;min-width:140px;padding:0 0.85rem;">'
        f'<div style="font-size:2.1rem;font-weight:700;color:#176B3A;line-height:1.1;font-variant-numeric:tabular-nums;">{hg} – {ag}</div>'
        f'<div style="font-size:0.75rem;color:#4D5A4D;margin-top:0.25rem;font-variant-numeric:tabular-nums;">{escape(ht_txt or "Full Time")}</div>'
        f'<div style="display:inline-block;margin-top:0.35rem;padding:0.18rem 0.55rem;background:#FFFFFF;border:1px solid #D6E0D6;'
        f'border-radius:3px;font-size:0.68rem;font-weight:700;text-transform:uppercase;letter-spacing:0.06em;color:#176B3A;">{escape(result_label)}</div>'
        "</div>"
        # Away club
        '<div style="flex:1 1 200px;display:flex;align-items:center;justify-content:flex-start;gap:0.85rem;text-align:left;">'
        f"{away_logo}"
        f'<div><div style="font-size:1.12rem;font-weight:700;color:#202820;line-height:1.2;">{escape(away_name)}</div>'
        '<div style="font-size:0.72rem;font-weight:600;text-transform:uppercase;letter-spacing:0.06em;color:#4D5A4D;margin-top:0.15rem;">Away</div></div>'
        "</div>"
        "</div>"
        '<div style="text-align:center;font-size:0.78rem;color:#4D5A4D;margin-top:1rem;'
        f'padding-top:0.68rem;border-top:1px solid #E5EAE5;">{escape("  ·  ".join(meta_parts))}</div>'
        "</div>"
    )
    st.markdown(html, unsafe_allow_html=True)


def render(status: DataSourceStatus) -> None:
    """Render the Match Analysis page powered by saved local CSV snapshots."""
    cfg = status.api_settings
    datasets = load_all_processed_datasets(
        league_id=cfg.default_league_id,
        season=cfg.default_season,
    )
    fixtures_raw = datasets["fixtures"]
    standings = datasets["standings"]

    matches = enrich_matches(fixtures_raw)
    if matches.empty:
        render_page_header(
            title="Match Analysis",
            subtitle="Explore completed Premier League fixtures, score breakdowns, and season-wide match trends.",
            section_group="Competitions  /  Fixtures",
            status_label=status.summary_label,
            status_active=status.has_any_source,
        )
        render_empty_state(
            title="No completed match snapshot available",
            message=(
                f"Run the ingestion pipeline to save fixtures.csv into "
                f"{get_snapshot_dir(cfg.default_league_id, cfg.default_season)}."
            ),
        )
        return

    meta = get_match_analysis_meta(matches)
    league_name = meta["league_name"]
    season_label = meta["season_label"]

    render_page_header(
        title="Match Analysis",
        subtitle=(
            f"Explore all {len(matches)} completed {league_name} {season_label} matches — "
            "filter fixtures, inspect scoreline details against club venue averages, and review season-wide patterns."
        ),
        section_group=f"Competitions  /  {league_name} {season_label}",
        status_label=f"{len(matches)} Matches Loaded",
        status_active=True,
    )

    # 1. Match Explorer
    render_section_heading(
        "Match Explorer",
        meta="Filter by club, matchday, result, date range, or team search",
    )

    club_options = ["All Clubs"] + sorted(
        set(matches["home_team"].dropna().astype(str))
        | set(matches["away_team"].dropna().astype(str))
    )
    md_values = sorted(matches["matchday"].dropna().astype(int).unique().tolist())
    md_options = ["All Matchdays"] + [str(m) for m in md_values]

    valid_dates = matches["date_only"].dropna()
    min_dt = valid_dates.min() if not valid_dates.empty else None
    max_dt = valid_dates.max() if not valid_dates.empty else None

    fc1, fc2, fc3, fc4, fc5 = st.columns([1.2, 0.95, 0.95, 1.35, 1.25], gap="medium")
    with fc1:
        club_filter = st.selectbox("Club", options=club_options, index=0, key="match_filter_club")
    with fc2:
        md_filter = st.selectbox("Matchday", options=md_options, index=0, key="match_filter_md")
    with fc3:
        res_filter = st.selectbox(
            "Result",
            options=["All Results", "Home Win", "Away Win", "Draw"],
            index=0,
            key="match_filter_result",
        )
    with fc4:
        date_bounds = st.date_input(
            "Date range",
            value=(min_dt, max_dt) if (min_dt and max_dt) else (),
            min_value=min_dt,
            max_value=max_dt,
            key="match_filter_dates",
        )
    with fc5:
        team_search = st.text_input(
            "Search teams",
            placeholder="e.g. Arsenal",
            key="match_filter_search",
        )

    date_start = date_end = None
    if isinstance(date_bounds, (tuple, list)) and len(date_bounds) == 2:
        date_start, date_end = date_bounds[0], date_bounds[1]
    elif isinstance(date_bounds, (tuple, list)) and len(date_bounds) == 1:
        date_start = date_bounds[0]

    filtered = filter_matches(
        matches_df=matches,
        club=club_filter,
        matchday=md_filter,
        result_label=res_filter,
        date_start=date_start,
        date_end=date_end,
        search_query=team_search,
    )

    cap_col, count_col = st.columns([1.4, 2.6], gap="medium", vertical_alignment="center")
    with cap_col:
        row_limit_label = st.selectbox(
            "Rows to display",
            options=["Latest 20", "Latest 40", "Show all"],
            index=0,
            key="match_explorer_limit",
        )
    with count_col:
        st.markdown(
            f'<div style="text-align:right;font-size:0.78rem;color:#4D5A4D;">'
            f"Showing <strong>{len(filtered)}</strong> of {len(matches)} completed matches"
            f"</div>",
            unsafe_allow_html=True,
        )

    if not filtered.empty:
        if row_limit_label == "Latest 20":
            table_df = filtered.head(20)
        elif row_limit_label == "Latest 40":
            table_df = filtered.head(40)
        else:
            table_df = filtered

        explorer_rows = []
        for _, r in table_df.iterrows():
            ht_sub = ""
            if pd.notna(r.get("halftime_home")) and pd.notna(r.get("halftime_away")):
                ht_sub = (
                    f'<div style="font-size:0.68rem;color:#697669;">'
                    f"HT {int(r['halftime_home'])}–{int(r['halftime_away'])}</div>"
                )
            score_cell = f"__RAW__<div><strong>{int(r['home_goals'])} – {int(r['away_goals'])}</strong>{ht_sub}</div>"
            explorer_rows.append(
                [
                    _fmt_int(r.get("matchday")),
                    str(r.get("date_label")),
                    render_team_cell_html(
                        str(r["home_team"]),
                        int(r["home_team_id"]) if pd.notna(r.get("home_team_id")) else None,
                        size=20,
                        bold=True,
                    ),
                    score_cell,
                    render_team_cell_html(
                        str(r["away_team"]),
                        int(r["away_team_id"]) if pd.notna(r.get("away_team_id")) else None,
                        size=20,
                        bold=True,
                    ),
                    str(r.get("result_label")),
                    str(r["venue"]) if pd.notna(r.get("venue")) else "—",
                ]
            )
        render_clean_table(
            headers=["MD", "Date", "Home", "Score", "Away", "Result", "Venue"],
            rows=explorer_rows,
            alignments=["center", "left", "left", "center", "left", "center", "left"],
        )
    else:
        render_empty_state(
            title="No matches match your filters",
            message="Adjust the club, matchday, result, date range, or search query to view fixtures.",
        )

    # 2. Match Details
    render_section_heading(
        "Match Details",
        meta="Select a fixture from the filtered results to inspect full available data",
    )
    if not filtered.empty:
        # Default to highest-scoring match within filtered view for immediate insight
        default_match_id = int(
            filtered.sort_values(["total_goals", "date"], ascending=[False, False]).iloc[0]["match_id"]
        )
        option_labels = filtered["display_label"].tolist()
        label_to_id = dict(zip(option_labels, filtered["match_id"].astype(int).tolist()))
        default_idx = next(
            (i for i, lbl in enumerate(option_labels) if label_to_id[lbl] == default_match_id),
            0,
        )
        selected_label = st.selectbox(
            "Select match",
            options=option_labels,
            index=default_idx,
            key="match_detail_select",
        )
        selected_id = label_to_id[selected_label]
        detail = get_match_details(matches, standings, selected_id)

        if detail:
            m_row = detail["match"]
            h_ctx = detail["home_ctx"]
            a_ctx = detail["away_ctx"]

            _render_scoreboard_banner(m_row)

            det_left, det_right = st.columns(2, gap="medium")
            with det_left:
                with st.container(border=True):
                    st.markdown(
                        '<div class="fppa-chart-frame-head">'
                        '<span class="fppa-chart-frame-title">Goals by Half</span>'
                        '<span class="fppa-chart-frame-type">Match Breakdown</span>'
                        "</div>",
                        unsafe_allow_html=True,
                    )
                    render_plotly_chart(
                        build_selected_match_halves_chart(m_row),
                        key="match_detail_halves_chart",
                    )
            with det_right:
                with st.container(border=True):
                    st.markdown(
                        '<div class="fppa-chart-frame-head">'
                        '<span class="fppa-chart-frame-title">Goals vs. Season Venue Average</span>'
                        '<span class="fppa-chart-frame-type">Context</span>'
                        "</div>",
                        unsafe_allow_html=True,
                    )
                    render_plotly_chart(
                        build_match_vs_season_avg_chart(m_row, h_ctx, a_ctx),
                        key="match_detail_venue_avg_chart",
                    )

            render_vertical_spacer("sm")
            fh_h = _fmt_int(m_row.get("halftime_home"))
            fh_a = _fmt_int(m_row.get("halftime_away"))
            sh_h = _fmt_int(m_row.get("second_half_home"))
            sh_a = _fmt_int(m_row.get("second_half_away"))

            render_clean_table(
                headers=[f"{m_row['home_team']} (Home)", "Statistic", f"{m_row['away_team']} (Away)"],
                rows=[
                    [f"__RAW__<strong>{int(m_row['home_goals'])}</strong>", "Full-Time Goals", f"__RAW__<strong>{int(m_row['away_goals'])}</strong>"],
                    [fh_h, "1st-Half Goals", fh_a],
                    [sh_h, "2nd-Half Goals", sh_a],
                    [h_ctx.get("venue_record", "—"), "Season Home / Away Record", a_ctx.get("venue_record", "—")],
                    [_fmt_float(h_ctx.get("venue_avg_gf"), 2), "Season Venue Avg Goals Scored", _fmt_float(a_ctx.get("venue_avg_gf"), 2)],
                    [_fmt_float(h_ctx.get("venue_avg_ga"), 2), "Season Venue Avg Goals Conceded", _fmt_float(a_ctx.get("venue_avg_ga"), 2)],
                    [f"#{h_ctx['rank']}" if h_ctx.get("rank") else "—", "Final League Position", f"#{a_ctx['rank']}" if a_ctx.get("rank") else "—"],
                ],
                alignments=["right", "center", "left"],
            )

            render_vertical_spacer("sm")
            render_info_card(
                title="Event-Level Match Statistics Not Yet Cached",
                body=(
                    "Our saved fixtures.csv snapshot includes full-time and half-time scores, "
                    "matchday, venue, and referee data. Per-match event statistics (shots, shots on target, "
                    "possession, pass accuracy, corners, fouls, yellow cards, and red cards) come from "
                    "API-Football's separate /fixtures/statistics?fixture={id} endpoint and are not fetched "
                    "automatically to stay within the 100 requests/day free quota. None are shown as zero."
                ),
                tinted=True,
            )

    # 3. Season-Wide Match Visualizations
    render_section_heading(
        "Match-Level Visualizations",
        meta=f"Across all {len(matches)} completed {league_name} {season_label} matches",
    )
    outcomes = compute_result_outcome_counts(matches)
    goals_dist = compute_goals_distribution(matches)
    top_matches = get_highest_scoring_matches(matches, limit=10)
    halves = compute_halves_summary(matches)

    v1, v2 = st.columns(2, gap="medium")
    with v1:
        with st.container(border=True):
            st.markdown(
                '<div class="fppa-chart-frame-head">'
                '<span class="fppa-chart-frame-title">Home Wins vs. Away Wins vs. Draws</span>'
                '<span class="fppa-chart-frame-type">Outcomes</span>'
                "</div>",
                unsafe_allow_html=True,
            )
            render_plotly_chart(
                build_match_outcomes_bar(outcomes),
                key="match_outcomes_bar",
            )
    with v2:
        with st.container(border=True):
            st.markdown(
                '<div class="fppa-chart-frame-head">'
                '<span class="fppa-chart-frame-title">Goals Distribution Across Matches</span>'
                '<span class="fppa-chart-frame-type">Histogram</span>'
                "</div>",
                unsafe_allow_html=True,
            )
            render_plotly_chart(
                build_match_goals_histogram(goals_dist),
                key="match_goals_dist_hist",
            )

    render_vertical_spacer("sm")
    v3, v4 = st.columns(2, gap="medium")
    with v3:
        with st.container(border=True):
            st.markdown(
                '<div class="fppa-chart-frame-head">'
                '<span class="fppa-chart-frame-title">Top 10 Highest-Scoring Matches</span>'
                '<span class="fppa-chart-frame-type">Stacked Goals</span>'
                "</div>",
                unsafe_allow_html=True,
            )
            render_plotly_chart(
                build_highest_scoring_matches_bar(top_matches),
                key="match_highest_scoring_bar",
            )
    with v4:
        with st.container(border=True):
            st.markdown(
                '<div class="fppa-chart-frame-head">'
                '<span class="fppa-chart-frame-title">Average Goals per Matchday</span>'
                '<span class="fppa-chart-frame-type">Trendline</span>'
                "</div>",
                unsafe_allow_html=True,
            )
            render_plotly_chart(
                build_scoring_trend_chart(
                    meta["matchday_trend"],
                    season_avg_gpm=meta["avg_gpm"],
                ),
                key="match_avg_gpm_trend",
            )

    render_vertical_spacer("md")
    halves_note = ""
    if halves["first_half"] is not None and halves["second_half"] is not None:
        fh_pct = halves["first_half"] / halves["total"] * 100
        sh_pct = halves["second_half"] / halves["total"] * 100
        halves_note = (
            f"1st-half goals: {halves['first_half']} ({fh_pct:.1f}%) · "
            f"2nd-half goals: {halves['second_half']} ({sh_pct:.1f}%) across {len(matches)} matches. "
        )
    st.caption(
        f"{halves_note}Data source: local processed CSV snapshot "
        f"({get_snapshot_dir(cfg.default_league_id, cfg.default_season).name}). Zero live API requests made."
    )
