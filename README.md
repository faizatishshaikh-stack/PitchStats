# PitchStats

**Football Performance & Team Analytics** — *See the game beyond the score.*

A modular Python and Streamlit football analytics platform built with **Pandas**, **NumPy**, **Plotly**, and **Requests**, powered by **API-Football v3** snapshots (initially focused on **Premier League 2024–25**, `league_id = 39`). All analytics pages run strictly from locally cached CSV snapshots and cached PNG media assets with zero live API calls on page load.

---

## Implemented Sections (9 Pages)

1. **Overview Dashboard** — KPIs, standings preview, team performance scatter/points chart, matchday scoring trend, Top Scorers & Top Assists with player portraits, and season highlights.
2. **Player Analytics** — Searchable/filterable player explorer, detailed player profiles (Attacking, Passing, Defensive), recorded-action charts, and leaderboards.
3. **Team Analytics** — Club selector across all 20 teams, club profile cards, club vs. league average benchmarks, home/away splits, cumulative points progression, and filterable match history.
4. **Player Comparison** — Side-by-side comparison of any two distinct single-season players with radar chart, share bars, dual-scale playing-time subplot, and strictly comparable metric tables.
5. **League Insights** — Full sortable/filterable 20-club table (subtle top-4 & relegation cues), attacking/defensive analysis, home vs. away splits, half-season consistency dumbbell, goal distribution, and key findings.
6. **Performance Rankings** — 8 player leaderboards with Top 3 podium strip, position/club/min-appearances/sort filters, contextual charts, and anomaly disclosures.
7. **Match Analysis** — Match explorer across all 380 fixtures, editorial scoreboard details, half-by-half breakdowns, season venue-average context, and league-wide match visuals.
8. **Data Insights** — Dynamic automated findings, Pearson correlation matrix & OLS regression scatters, player efficiency analysis, top exact scorelines, 1st vs. 2nd half trends, plus collapsed maintenance/cache controls.
9. **About Project** — Architecture, technology stack, design tokens, dataset coverage/limitations, and project status.

---

## Project Structure

```text
Data Analytics Project/
├── app.py                              # Entry point, page config, CSS, top bar, sidebar & routing
├── requirements.txt                    # Minimal core dependencies
├── .env.example                        # Safe template for local environment variables
├── .gitignore                          # Excludes .env, secrets, caches, venv, datasets & media
├── .streamlit/
│   ├── config.toml                     # White-and-green Streamlit theme configuration
│   └── secrets.toml.example            # Safe template for Streamlit secrets
├── config/
│   ├── settings.py                     # Branding, API-Football defaults & secret resolution
│   ├── theme.py                        # Canonical colour palette & design tokens
│   └── navigation.py                   # Ordered 9-section navigation registry with line icons
├── components/
│   ├── styles.py                       # Global responsive white-and-green editorial CSS
│   ├── topbar.py                       # Compact top bar (breadcrumb, competition, season)
│   ├── sidebar.py                      # PitchStats logo & grouped icon navigation
│   ├── layout.py                       # Page headers, section headings, tables, notice banner, footer
│   ├── cards.py                        # KPI cards & informational cards
│   ├── empty_states.py                 # Reusable empty-state panels
│   ├── media.py                        # Club emblems, player portraits, profile cards, form pills
│   ├── charts.py                       # Shared Plotly theme & Overview chart builders
│   ├── league_charts.py                # League Insights Plotly visualizations
│   ├── team_charts.py                  # Team Analytics Plotly visualizations
│   ├── match_charts.py                 # Match Analysis Plotly visualizations
│   ├── player_charts.py                # Player Analytics Plotly visualizations
│   ├── comparison_charts.py            # Player Comparison radar, subplot & share charts
│   ├── rankings_charts.py              # Podium cards & Performance Rankings charts
│   └── insights_charts.py              # Correlation heatmap, regressions & scoreline charts
├── services/
│   ├── api_client.py                   # Requests client, HTTP/JSON error parsing & safe caching
│   ├── api_football_mapper.py          # Pure API-Football v3 JSON -> DataFrame mappers
│   ├── api_football.py                 # Premier League endpoint fetchers (quota-guarded)
│   ├── ingestion.py                    # Fetch -> clean -> validate -> save orchestrator
│   ├── media_cache.py                  # Local CDN caching for club emblems & player photos
│   ├── cache_manager.py                # Cache TTL inspection & clear controls
│   └── data_service.py                 # Unified API & local dataset readiness facade
├── data_processing/
│   ├── schemas.py                      # Canonical dataset contracts & empty DataFrame factories
│   ├── loaders.py                      # CSV/Excel discovery & cached loading helpers
│   ├── cleaning.py                     # Dtype normalization, deduplication & safe rates
│   ├── validation.py                   # Schema, duplicate, null & domain validation reports
│   ├── storage.py                      # Snapshot save/load with mtime-keyed Streamlit caching
│   ├── processors.py                   # Column standardization & per-90 helper utilities
│   ├── analytics.py                    # Shared KPIs, matchday trends & anomaly splitting
│   ├── league_analytics.py             # Standings enrichment, consistency & findings
│   ├── team_analytics.py               # Club history, venue splits & avg points curve
│   ├── match_analytics.py              # Match enrichment, filtering & outcome summaries
│   ├── player_analytics.py             # Player enrichment, filtering & ranking helpers
│   ├── player_comparison.py            # Comparison pool, comparability & radar scaling
│   ├── rankings.py                     # 8 leaderboard specs & Attacking Index composite
│   └── insights.py                     # Correlations, OLS fits, scorelines & dynamic findings
├── views/                              # Nine modular page views
└── data/
    ├── raw/                            # Future historical CSV / Excel files (gitignored)
    ├── processed/                      # Cleaned API-Football snapshots + metadata (gitignored)
    └── media/                          # Cached club emblem & player portrait PNGs (gitignored)
```

---

## Quick Start

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

---

## API-Football & Dataset Configuration

Credentials are never hardcoded or committed. Copy `.env.example` to `.env` (or `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml`):

```ini
FOOTBALL_API_PROVIDER=api-football
FOOTBALL_API_KEY=your_api_football_key_here
FOOTBALL_DEFAULT_LEAGUE_ID=39
FOOTBALL_DEFAULT_SEASON=2024
API_TIMEOUT_SECONDS=15
API_CACHE_TTL_SECONDS=900
DATASET_CACHE_TTL_SECONDS=300
```

- **Quota protection:** `services/ingestion.py` saves cleaned CSVs under `data/processed/league_<id>_season_<season>/` so Streamlit reads locally with **zero live API calls**. Initial Premier League 2024–25 ingestion used only `8 / 100` daily free-tier requests.
- **Media caching:** `services/media_cache.py` downloads club emblems (`20/20`) and player portraits (`72/72`) from `media.api-sports.io` without sending an API key or consuming daily API data quota, with crisp SVG monogram fallbacks if an image is unavailable.

---

## Known Data Limitations (Premier League 2024–25 Free Plan)

- **Partial player profiles:** `players.csv` currently holds `40` retrieved records (`2 of 57` API pages) to protect the `100` requests/day free-tier limit.
- **Excluded multi-club/season anomalies:** `5` rows from API-Football `/players/topscorers` report `54–76` appearances in a 38-match season. They are automatically excluded from single-season rankings and disclosed transparently in expandable notes.
- **Unavailable metrics:** Expected goals/assists (`xG`, `xA`), `clearances`, and per-match event statistics (`shots`, `possession`, `pass accuracy`, `corners`, `fouls`, `cards` from `/fixtures/statistics`) are not present in the cached free-tier snapshots and are omitted or displayed as `N/A` — never as zero.
- **Odds coverage:** Disabled (`false`) for Premier League 2024 under the current API-Football plan.

---

## Design System

Strict white-and-green palette:

| Token | Hex | Usage |
| --- | --- | --- |
| White | `#FFFFFF` | Primary canvas, cards, chart backgrounds |
| Primary Green | `#176B3A` | Brand mark, active nav bar, KPI accents, primary series |
| Light Green | `#F3F8F2` | Header banner, notice banners, table headers, subtle highlights |
| Secondary Green | `#2E8B57` | Chart accents, hover borders, subtle dividers |
| Dark Text | `#202820` | Headings, body text, tabular metrics |
| Borders | `#E5EAE5` | Hairline dividers, card borders, gridlines |

---

## Project Status

- **Phase 1–5 (Complete):** Modular foundation, API-Football v3 ingestion/validation/caching, local media caching, all 9 interactive sections, PitchStats branding, responsive layout breakpoints, and documentation.
- **Future Extensions:** Broader player pagination, optional `/fixtures/statistics` match-event caching, and interactive historical CSV/Excel upload and column mapping.
