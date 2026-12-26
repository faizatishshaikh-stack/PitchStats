"""4. Player Comparison — side-by-side statistical benchmarking."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from components.charts import render_plotly_chart
from components.comparison_charts import (
    build_diverging_share_chart,
    build_goals_assists_comparison_bar,
    build_minutes_appearances_chart,
    build_player_radar_chart,
)
from components.empty_states import render_empty_state
from components.layout import (
    render_clean_table,
    render_page_header,
    render_section_heading,
    render_vertical_spacer,
)
from components.media import render_entity_profile_card, render_player_cell_html
from data_processing.analytics import format_season_label
from data_processing.player_comparison import (
    build_comparison_pool,
    compute_radar_scaling,
    format_metric_value,
    format_player_option,
    get_comparable_metrics,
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


def _profile_subtitle(row: dict[str, object]) -> str:
    parts: list[str] = []
    if pd.notna(row.get("position")):
        parts.append(str(row["position"]))
    if pd.notna(row.get("age")):
        parts.append(f"Age {int(row['age'])}")
    if pd.notna(row.get("nationality")):
        parts.append(str(row["nationality"]))
    return " · ".join(parts) if parts else "Premier League Player"


def _leader_badge(leader: str, name_a: str, name_b: str) -> str:
    if leader == "A":
        return f'__RAW__<span class="fppa-badge" style="padding:0.15rem 0.5rem;font-size:0.7rem;">{name_a}</span>'
    if leader == "B":
        return f'__RAW__<span class="fppa-badge" style="padding:0.15rem 0.5rem;font-size:0.7rem;">{name_b}</span>'
    return '__RAW__<span class="fppa-badge fppa-badge--neutral" style="padding:0.15rem 0.5rem;font-size:0.7rem;">Tie</span>'


def render(status: DataSourceStatus) -> None:
    """Render the Player Comparison page using saved local CSV snapshots."""
    cfg = status.api_settings
    datasets = load_all_processed_datasets(
        league_id=cfg.default_league_id,
        season=cfg.default_season,
    )
    metadata = load_metadata(
        league_id=cfg.default_league_id,
        season=cfg.default_season,
    )

    pool, flagged = build_comparison_pool(
        players=datasets["players"],
        top_scorers=datasets["top_scorers"],
        top_assists=datasets["top_assists"],
        max_appearances=38,
    )

    season_label = format_season_label(
        (metadata or {}).get("season") or cfg.default_season
    )
    league_name = ((metadata or {}).get("coverage") or {}).get("league_name") or "Premier League"
    player_meta = ((metadata or {}).get("categories") or {}).get("players") or {}
    pages_txt = (
        f"{player_meta['paging_current']} of {player_meta['paging_total']} API pages"
        if player_meta.get("paging_current") and player_meta.get("paging_total")
        else "partial paginated sample"
    )

    render_page_header(
        title="Player Comparison",
        subtitle=(
            f"Compare any two cached single-season {league_name} {season_label} players side by side "
            "using only metrics available for both players."
        ),
        section_group=f"Core  /  {league_name} {season_label}",
        status_label=f"{len(pool)} Players Available",
        status_active=len(pool) >= 2,
    )

    if len(pool) < 2:
        render_empty_state(
            title="At least two players are required for comparison",
            message=(
                f"Run the ingestion pipeline to save player CSV snapshots into "
                f"{get_snapshot_dir(cfg.default_league_id, cfg.default_season)}."
            ),
        )
        return

    # Compact coverage notice
    st.markdown(
        '<div style="background:#F3F8F2;border:1px solid #E5EAE5;border-left:3px solid #2E8B57;'
        'border-radius:4px;padding:0.65rem 0.95rem;font-size:0.8rem;color:#4D5A4D;">'
        f'<strong style="color:#202820;">Coverage Notice:</strong> '
        f"Pool contains <strong>{len(pool)} unique single-season players</strong> merged from "
        f"<code>players.csv</code> ({pages_txt}), <code>top_scorers.csv</code>, and "
        "<code>top_assists.csv</code>. Anomalous &gt;38-appearance rows are excluded. "
        "Only statistics present for both players are compared."
        "</div>",
        unsafe_allow_html=True,
    )

    # 1. Player Selection (prevents selecting the same player twice)
    render_section_heading(
        "Select Players to Compare",
        meta="Searchable dropdowns · Duplicate selection prevented automatically",
    )

    labels = [format_player_option(r) for _, r in pool.iterrows()]
    label_to_idx = {lbl: idx for idx, lbl in enumerate(labels)}

    sel_left, sel_right = st.columns(2, gap="medium")
    with sel_left:
        label_a = st.selectbox(
            "Player A",
            options=labels,
            index=0,
            key="compare_player_a",
        )
    options_b = [lbl for lbl in labels if lbl != label_a]
    with sel_right:
        label_b = st.selectbox(
            "Player B",
            options=options_b,
            index=0,
            key="compare_player_b",
        )

    player_a = pool.iloc[label_to_idx[label_a]].to_dict()
    player_b = pool.iloc[label_to_idx[label_b]].to_dict()
    name_a = str(player_a["player_name"])
    name_b = str(player_b["player_name"])

    # 2. Side-by-Side Player Profile Cards
    render_vertical_spacer("sm")
    prof_left, prof_right = st.columns(2, gap="medium")
    with prof_left:
        render_entity_profile_card(
            title=name_a,
            subtitle=_profile_subtitle(player_a),
            player_id=int(player_a["player_id"]) if pd.notna(player_a.get("player_id")) else None,
            team_id=int(player_a["team_id"]) if pd.notna(player_a.get("team_id")) else None,
            team_name=str(player_a["team"]) if pd.notna(player_a.get("team")) else None,
            stats=[
                ("Apps", _fmt_int(player_a.get("appearances"))),
                ("Minutes", _fmt_int(player_a.get("minutes"))),
                ("Goals", _fmt_int(player_a.get("goals"))),
                ("Assists", _fmt_int(player_a.get("assists"))),
                ("G+A", _fmt_int(player_a.get("goal_contributions"))),
            ],
        )
    with prof_right:
        render_entity_profile_card(
            title=name_b,
            subtitle=_profile_subtitle(player_b),
            player_id=int(player_b["player_id"]) if pd.notna(player_b.get("player_id")) else None,
            team_id=int(player_b["team_id"]) if pd.notna(player_b.get("team_id")) else None,
            team_name=str(player_b["team"]) if pd.notna(player_b.get("team")) else None,
            stats=[
                ("Apps", _fmt_int(player_b.get("appearances"))),
                ("Minutes", _fmt_int(player_b.get("minutes"))),
                ("Goals", _fmt_int(player_b.get("goals"))),
                ("Assists", _fmt_int(player_b.get("assists"))),
                ("G+A", _fmt_int(player_b.get("goal_contributions"))),
            ],
        )

    comparable, unavailable = get_comparable_metrics(player_a, player_b)

    # 3. Visual Comparisons
    render_section_heading(
        "Visual Comparison",
        meta=f"{len(comparable)} comparable metric(s) available for both players",
    )

    row1_left, row1_right = st.columns(2, gap="medium")
    with row1_left:
        with st.container(border=True):
            st.markdown(
                '<div class="fppa-chart-frame-head">'
                '<span class="fppa-chart-frame-title">Goals, Assists &amp; Contributions</span>'
                '<span class="fppa-chart-frame-type">Output</span>'
                "</div>",
                unsafe_allow_html=True,
            )
            ga_fig = build_goals_assists_comparison_bar(player_a, player_b)
            if ga_fig is not None:
                render_plotly_chart(ga_fig, key="compare_ga_bar")
            else:
                render_empty_state(
                    title="Attacking totals not comparable",
                    message="One or both selected players lack recorded goals or assists data.",
                )

    with row1_right:
        with st.container(border=True):
            st.markdown(
                '<div class="fppa-chart-frame-head">'
                '<span class="fppa-chart-frame-title">Appearances &amp; Minutes Played</span>'
                '<span class="fppa-chart-frame-type">Playing Time</span>'
                "</div>",
                unsafe_allow_html=True,
            )
            time_fig = build_minutes_appearances_chart(player_a, player_b)
            if time_fig is not None:
                render_plotly_chart(time_fig, key="compare_time_chart")
            else:
                render_empty_state(
                    title="Playing-time data not comparable",
                    message="One or both selected players lack recorded appearances or minutes.",
                )

    render_vertical_spacer("sm")
    radar_rows = compute_radar_scaling(pool, comparable, max_axes=7)

    row2_left, row2_right = st.columns(2, gap="medium")
    with row2_left:
        with st.container(border=True):
            st.markdown(
                '<div class="fppa-chart-frame-head">'
                '<span class="fppa-chart-frame-title">Performance Radar</span>'
                '<span class="fppa-chart-frame-type">Pool-Indexed</span>'
                "</div>",
                unsafe_allow_html=True,
            )
            radar_fig = build_player_radar_chart(radar_rows, name_a, name_b)
            if radar_fig is not None:
                render_plotly_chart(radar_fig, key="compare_radar_chart")
                st.caption(
                    f"Each axis is indexed 0–100 relative to the maximum recorded value among the "
                    f"{len(pool)} cached single-season players (not league-wide percentiles)."
                )
            else:
                render_empty_state(
                    title="At least 3 comparable metrics needed for radar",
                    message=(
                        "Select two players who both have valid non-zero attacking, passing, "
                        "or defensive records to plot a radar comparison."
                    ),
                )

    with row2_right:
        with st.container(border=True):
            st.markdown(
                '<div class="fppa-chart-frame-head">'
                '<span class="fppa-chart-frame-title">Metric-by-Metric Head-to-Head</span>'
                '<span class="fppa-chart-frame-type">Share Bars</span>'
                "</div>",
                unsafe_allow_html=True,
            )
            share_fig = build_diverging_share_chart(comparable, name_a, name_b)
            if share_fig is not None:
                render_plotly_chart(share_fig, key="compare_share_bar")
            else:
                render_empty_state(
                    title="No comparable non-zero metrics",
                    message="Select players with overlapping recorded statistics to display share bars.",
                )

    # 4. Statistical Comparison Tables (strictly comparable metrics only)
    render_section_heading(
        "Detailed Statistical Comparison",
        meta="Only metrics with valid values for both players are shown",
    )
    if comparable:
        for group_name in ("Attacking", "Passing", "Defensive"):
            grp_rows = [m for m in comparable if m["group"] == group_name]
            if not grp_rows:
                continue
            st.markdown(
                '<div class="fppa-subtable-head">'
                f'<span class="fppa-subtable-title">{group_name}</span>'
                f'<span class="fppa-subtable-meta">{len(grp_rows)} comparable</span>'
                "</div>",
                unsafe_allow_html=True,
            )
            render_clean_table(
                headers=["Metric", name_a, name_b, "Difference (A − B)", "Higher Value"],
                rows=[
                    [
                        m["label"],
                        f"__RAW__<strong>{format_metric_value(m['val_a'], m['fmt'])}</strong>"
                        if m["leader"] == "A"
                        else format_metric_value(m["val_a"], m["fmt"]),
                        f"__RAW__<strong>{format_metric_value(m['val_b'], m['fmt'])}</strong>"
                        if m["leader"] == "B"
                        else format_metric_value(m["val_b"], m["fmt"]),
                        f"{m['diff']:+.0f}" if m["fmt"] == "int" else f"{m['diff']:+.2f}",
                        _leader_badge(m["leader"], name_a, name_b),
                    ]
                    for m in grp_rows
                ],
                alignments=["left", "right", "right", "right", "center"],
            )
            render_vertical_spacer("sm")

        st.caption(
            "Note: 'Higher Value' indicates which player holds the larger recorded number for that "
            "single statistic only — it does not imply overall superiority across roles or playing time."
        )
    else:
        render_empty_state(
            title="No overlapping statistics available",
            message="One or both selected players have missing or zero-appearance data across all tracked metrics.",
        )

    # Disclose excluded / missing metrics transparently
    omitted_list = list(unavailable) + ["Clearances (not in API)", "xG / xA (not in API)"]
    with st.expander(f"Metrics omitted from this comparison ({len(omitted_list)})"):
        st.caption(
            "The following metrics were excluded because they are unavailable for one or both "
            "selected players in our saved snapshots (never replaced with zero):"
        )
        st.write(", ".join(omitted_list))

    if not flagged.empty:
        with st.expander(
            f"Data integrity note: {len(flagged)} API-Football record(s) excluded (>38 appearances)"
        ):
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
        f"Data source: local processed CSV snapshots ({get_snapshot_dir(cfg.default_league_id, cfg.default_season).name}). "
        "Zero live API requests made. Missing statistics are displayed as N/A and excluded from comparisons."
    )
