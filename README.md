# PitchStats

**Football Performance & Team Analytics** — *See the game beyond the score.*

PitchStats is a modular Python and Streamlit football analytics platform for exploring league standings, club form, match outcomes, player output, and statistical relationships. It runs offline-first against locally saved **API-Football v3** snapshots (initially configured for **Premier League 2024–25**, `league_id = 39`) and cached PNG media assets, so navigating the app makes **zero live API calls**.

When cloned without local datasets, all eight analytics pages render clean empty states with no crashes or fabricated statistics until you ingest your own data.

---

## Implemented Sections (9 Pages)

1. **Overview Dashboard** — Season KPIs, standings preview, team performance scatter/points chart, matchday scoring trend, Top Scorers & Top Assists with player portraits, and season highlights.
2. **Player Analytics** — Searchable, filterable player explorer, detailed player profiles (Attacking, Passing, Defensive), recorded-action charts, and leaderboards.
3. **Team Analytics** — Club selector across all 20 clubs, profile cards, club vs. league average benchmarks, home/away splits, cumulative points progression, and filterable match history.
4. **Player Comparison** — Side-by-side comparison of any two distinct single-season players with radar chart, share bars, dual-scale playing-time subplot, and strictly comparable metric tables.
5. **League Insights** — Full sortable/filterable 20-club table (subtle top-4 & relegation cues), attacking/defensive analysis, home vs. away splits, half-season consistency dumbbell, goal distribution, and key findings.
6. **Performance Rankings** — 8 player leaderboards with Top 3 podium strip, position/club/min-appearances/sort filters, contextual charts, and anomaly disclosures.
7. **Match Analysis** — Match explorer across all 380 fixtures, editorial scoreboard details, half-by-half breakdowns, season venue-average context, and league-wide match visuals.
8. **Data Insights** — Dynamic automated findings, Pearson correlation matrix & OLS regression scatters, player efficiency analysis, top exact scorelines, 1st vs. 2nd half trends, plus collapsed maintenance/cache controls.
9. **About Project** — Official branding, architecture, technology stack, design tokens, dataset coverage/limitations, and project status.

---

## Technology Stack

| Layer | Technology |
| --- | --- |
| Frontend & App Framework | **Python 3.10+**, **Streamlit** |
| Data Analysis | **Pandas**, **NumPy**, **openpyxl** |
| Interactive Visualizations | **Plotly** |
| External API & Media Caching | **Requests**, **python-dotenv**, **Pillow** |
| Primary Data Provider | **API-Football v3** (`v3.football.api-sports.io` / RapidAPI) |

---

## Project Structure

```text
Data Analytics Project/
├── app.py                              # Entry point, page config, CSS, header, top bar & routing
├── requirements.txt                    # Core dependencies
├── .env.example                        # Safe template for local environment variables
├── .gitignore                          # Excludes .env, secrets, caches, venv, datasets & media
├── .streamlit/
│   ├── config.toml                     # White-and-green Streamlit theme configuration
│   └── secrets.toml.example            # Safe template for Streamlit secrets
├── assets/
│   └── brand/
│       ├── pitchstats_logo_original.jpg # Official full logo (used on About Project)
│       ├── pitchstats_symbol.png        # Official football-and-pitch symbol (brand header)
│       └── pitchstats_favicon.png       # Square browser favicon
├── config/
│   ├── settings.py                     # Branding, asset paths, API defaults & secret resolution
│   ├── theme.py                        # Canonical white-and-green colour palette & tokens
│   └── navigation.py                   # Ordered 9-section navigation registry with line icons
├── components/
│   ├── styles.py                       # Global responsive white-and-green editorial CSS
│   ├── brand_header.py                 # Reusable slim global PitchStats header
│   ├── topbar.py                       # Compact top bar (breadcrumb, competition, season)
│   ├── sidebar.py                      # Grouped icon sidebar navigation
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
│   ├── data_bundle.py                  # Private ZIP bundle builder & cloud cold-start loader
│   ├── media_cache.py                  # Local PNG cache + CDN/SVG fallback for crests & photos
│   ├── cache_manager.py                # Cache TTL inspection & clear controls
│   └── data_service.py                 # Unified API & local dataset readiness facade
├── scripts/
│   └── build_data_bundle.py            # CLI helper to package the deployment ZIP bundle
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
    ├── media/                          # Cached club emblem & player portrait PNGs (gitignored)
    └── bundles/                        # Local deployment ZIP bundles (gitignored)
```

---

## Installation

### Windows (PowerShell)

```powershell
git clone <your-repository-url>
cd "Data Analytics Project"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### macOS / Linux

```bash
git clone <your-repository-url>
cd "Data Analytics Project"
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

---

## API-Football Configuration

API keys and local credentials are **never** hardcoded or committed. Create your own free API key at [API-Football](https://www.api-football.com/) (free plan: `100` requests/day), then configure **one** of the following locally:

### Option A: `.env` file (recommended for local CLI + Streamlit)

Copy `.env.example` to `.env` and fill in your key:

- **PowerShell:** `Copy-Item .env.example .env`
- **macOS / Linux:** `cp .env.example .env`

```ini
FOOTBALL_API_PROVIDER=api-football
FOOTBALL_API_KEY=<paste_your_key_in_local_env_only>
FOOTBALL_DEFAULT_LEAGUE_ID=39
FOOTBALL_DEFAULT_SEASON=2024
API_TIMEOUT_SECONDS=15
API_CACHE_TTL_SECONDS=900
DATASET_CACHE_TTL_SECONDS=300
```

### Option B: Streamlit Secrets

Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and populate `FOOTBALL_API_KEY` there. When both exist, Streamlit secrets take precedence over environment variables.

> Both `.env` and `.streamlit/secrets.toml` are excluded by `.gitignore`. Never commit them.

---

## Generating Local Datasets & Media Cache

Processed CSV datasets (`data/processed/`) and downloaded PNG images (`data/media/`) are excluded from Git so each user generates their own fresh snapshot locally.

### 1. Ingest Football Data (API-Football v3)

From the project root with your virtual environment activated and `.env` configured, run:

```bash
python -c "from services.ingestion import ingest_competition_data; b = ingest_competition_data(league_id=39, season=2024, max_player_pages=2); print({k: (v.source_action, v.record_count, v.ok) for k, v in b.statuses.items()}); print('Requests attempted:', b.requests_attempted)"
```

This fetches, cleans, validates, and saves snapshots under `data/processed/league_39_season_2024/`:

- `standings.csv` (20 clubs)
- `team_profiles.csv` (20 clubs)
- `players.csv` (~40 players from `max_player_pages=2`)
- `top_scorers.csv` (~20 rows)
- `top_assists.csv` (~20 rows)
- `fixtures.csv` (380 fixtures & results)
- `metadata.json` (coverage, validation summary, quota info)

> **Quota note:** A full initial run with `max_player_pages=2` uses only **`8 / 100`** daily free-tier API requests. Subsequent runs reuse saved CSV files on disk unless you pass `force_refresh=True`. To use a different competition or season, change `league_id` / `season` (or update `FOOTBALL_DEFAULT_LEAGUE_ID` / `FOOTBALL_DEFAULT_SEASON` in `.env`).

### 2. Cache Club Emblems & Player Portraits (Optional)

PitchStats automatically displays clean SVG monogram fallbacks if images are missing. To cache real PNG club emblems and player portraits locally from API-Football's public CDN (`media.api-sports.io` — **does not use your API key or daily data quota**):

```bash
python -c "import pandas as pd; from data_processing.storage import load_all_processed_datasets; from services.media_cache import download_team_logos, download_player_photos; ds = load_all_processed_datasets(); tids = pd.concat([ds['standings']['team_id'], ds['team_profiles']['team_id']]).dropna().unique(); pids = pd.concat([ds['players']['player_id'], ds['top_scorers']['player_id'], ds['top_assists']['player_id']]).dropna().unique(); print('Teams:', download_team_logos(tids)); print('Players:', download_player_photos(pids))"
```

---

## Running the Application

```bash
streamlit run app.py
```

Open `http://localhost:8501` in your browser. All nine pages load from local snapshots with zero live API requests. If you launch the app **before** generating datasets, every analytics page gracefully displays structured empty states rather than errors or invented data.

---

## Deploying to Streamlit Community Cloud (Private Data Bundle)

To keep processed CSV datasets and cached images out of the public Git repository while avoiding cold-start API quota usage, PitchStats supports downloading a private ZIP bundle once per server process:

1. **Build the bundle locally** (writes a gitignored ZIP under `data/bundles/`, sanitizes `metadata.json`, and prints its SHA-256 checksum):

   ```bash
   python scripts/build_data_bundle.py
   ```

2. **Upload the ZIP to private storage** (for example, a Release asset on a separate **private** GitHub repository, or a private S3 / R2 / Supabase bucket).

3. **Deploy on Streamlit Community Cloud** pointing to branch `master`, main file `app.py`, and **Python 3.12 or 3.13** (Advanced Settings).

4. **Configure App Settings → Secrets** (never commit real values):

   ```toml
   DATA_BUNDLE_URL = "https://api.github.com/repos/<OWNER>/<PRIVATE_DATA_REPO>/releases/assets/<ASSET_ID>"
   DATA_BUNDLE_SHA256 = "<SHA256_FROM_BUILD_SCRIPT>"
   DATA_BUNDLE_AUTH_TOKEN = "<READ_ONLY_TOKEN>"
   DATA_BUNDLE_AUTH_HEADER = "Authorization"
   DATA_BUNDLE_TOKEN_SCHEME = "Bearer"
   DATA_BUNDLE_ACCEPT_HEADER = "application/octet-stream"
   DATA_BUNDLE_TIMEOUT_SECONDS = 45

   FOOTBALL_API_PROVIDER = "api-football"
   FOOTBALL_API_KEY = ""
   FOOTBALL_DEFAULT_LEAGUE_ID = 39
   FOOTBALL_DEFAULT_SEASON = 2024
   ```

   > When local PNGs are absent, club emblems and player portraits automatically fall back to API-Football's public CDN (`media.api-sports.io`, zero API quota) with inline SVG monogram `onerror` backups.

---

## Known Data Limitations (Premier League 2024–25 Free Plan)

- **Partial player profiles:** With `max_player_pages=2`, `players.csv` holds `40` retrieved records (`2 of 57` API pages) to protect the `100` requests/day free-tier limit.
- **Excluded multi-club/season anomalies:** `5` rows from API-Football `/players/topscorers` report `54–76` appearances in a 38-match season. They are automatically excluded from single-season rankings and disclosed in expandable notes.
- **Unavailable metrics:** Expected goals/assists (`xG`, `xA`), `clearances`, and per-match event statistics (`shots`, `possession`, `pass accuracy`, `corners`, `fouls`, `cards` from `/fixtures/statistics`) are not present in the cached free-tier snapshots and are omitted or displayed as `N/A` — never as zero.
- **Odds coverage:** Disabled (`false`) for Premier League 2024 under the API-Football free plan.

---

## Design System

Strict white-and-green palette:

| Token | Hex | Usage |
| --- | --- | --- |
| White | `#FFFFFF` | Primary canvas, cards, chart backgrounds |
| Primary Green | `#176B3A` | Brand accent, active nav bar, KPI accents, primary series |
| Light Green | `#F3F8F2` | Header banner, notice banners, table headers, subtle highlights |
| Secondary Green | `#2E8B57` | Chart accents, hover borders, subtle dividers |
| Dark Text | `#202820` | Headings, body text, tabular metrics |
| Borders | `#E5EAE5` | Hairline dividers, card borders, gridlines |

---

## Project Status

- **Phase 1–5 (Complete):** Modular foundation, API-Football v3 ingestion/validation/caching, local media caching, all 9 interactive sections, official PitchStats branding & global brand header, responsive layout breakpoints, and documentation.
- **Future Extensions:** Broader player pagination, optional `/fixtures/statistics` match-event caching, and interactive historical CSV/Excel upload and column mapping.
