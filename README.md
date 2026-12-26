# Football Player Performance & Team Analytics

A modular Python and Streamlit foundation for analyzing football player, team, league, and match statistics using Pandas, NumPy, Plotly, and Requests.

This initial release establishes the project architecture, strict white-and-green visual design system, nine-section navigation, secure API configuration scaffolding, caching layer, and honest empty states. No fabricated football statistics are included.

---

## Project Structure

```text
Data Analytics Project/
├── app.py                          # Entry point, page config, sidebar & view routing
├── requirements.txt                # Minimal core dependencies
├── .env.example                    # Template for local environment variables
├── .gitignore                      # Excludes secrets, .env, caches, venv, raw datasets
├── .streamlit/
│   ├── config.toml                 # White-and-green Streamlit theme configuration
│   └── secrets.toml.example        # Template for Streamlit secrets
├── config/
│   ├── settings.py                 # App constants, API settings & secret resolution
│   ├── theme.py                    # Canonical colour palette & design tokens
│   └── navigation.py               # Ordered 9-section navigation registry
├── components/
│   ├── styles.py                   # Global editorial CSS stylesheet
│   ├── layout.py                   # Page header, section headings, clean tables, footer
│   ├── cards.py                    # KPI placeholder cards & informational cards
│   ├── empty_states.py             # Reusable empty-state panels & disabled filter bars
│   ├── sidebar.py                  # Branded sidebar, grouped nav & source status
│   └── charts.py                   # Branded Plotly layout helper & chart frame placeholders
├── services/
│   ├── api_client.py               # Requests client, error/quota parsing & safe caching
│   ├── api_football_mapper.py      # Pure API-Football v3 JSON -> DataFrame mappers
│   ├── api_football.py             # Premier League fetchers for players, teams, standings, fixtures
│   ├── cache_manager.py            # Streamlit cache_data configuration & clear helpers
│   └── data_service.py             # Unified API & local dataset readiness facade
├── data_processing/
│   ├── schemas.py                  # Canonical dataset column contracts & empty frames
│   ├── loaders.py                  # CSV/Excel discovery & cached loading helpers
│   ├── processors.py               # Column normalization & per-90 rate foundation
│   └── analytics.py                # Structural summary helpers (ready to extend)
├── views/
│   ├── overview.py                 # 1. Overview Dashboard (default landing page)
│   ├── player_analytics.py         # 2. Player Analytics
│   ├── team_analytics.py           # 3. Team Analytics
│   ├── player_comparison.py        # 4. Player Comparison
│   ├── league_insights.py          # 5. League Insights
│   ├── performance_rankings.py     # 6. Performance Rankings
│   ├── match_analysis.py           # 7. Match Analysis
│   ├── data_insights.py            # 8. Data Insights
│   └── about.py                    # 9. About Project
└── data/
    ├── raw/                        # Place local CSV / Excel files here (gitignored)
    └── processed/                  # Staging folder for cleaned outputs (gitignored)
```

---

## Quick Start

### 1. Create and activate a virtual environment (recommended)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 2. Install dependencies

```powershell
pip install -r requirements.txt
```

### 3. Run the Streamlit app

```powershell
streamlit run app.py
```

The application opens on **Overview Dashboard** by default.

---

## Secure API & Dataset Configuration

Credentials are never hardcoded or committed to source control. Choose **either** option:

### Option A: Environment variables (`.env`)

Copy `.env.example` to `.env` and add your API-Football key:

```ini
FOOTBALL_API_PROVIDER=api-football
FOOTBALL_API_KEY=your_api_football_key_here
FOOTBALL_DEFAULT_LEAGUE_ID=39
FOOTBALL_DEFAULT_SEASON=2024
API_TIMEOUT_SECONDS=15
API_CACHE_TTL_SECONDS=900
DATASET_CACHE_TTL_SECONDS=300
```

Leave `FOOTBALL_API_BASE_URL` blank to use the default endpoint automatically:
- `api-football` (default, direct API-Sports v3) → `https://v3.football.api-sports.io` (`x-apisports-key`)
- `rapidapi` → `https://api-football-v1.p.rapidapi.com/v3` (`x-rapidapi-key` + `x-rapidapi-host`)
- `football-data` → `X-Auth-Token` (set `FOOTBALL_API_BASE_URL` explicitly)
- `custom` → `Authorization: Bearer <key>` (set `FOOTBALL_API_BASE_URL` explicitly)

### API-Football Module Usage (`services/api_football.py`)

All fetch functions default to Premier League (`league_id=39`) and `FOOTBALL_DEFAULT_SEASON`, cache **only successful** responses via `st.cache_data`, and return a structured `FetchResult` containing a canonical Pandas DataFrame (empty on error, never fabricated):

- `fetch_teams()` → `team_profiles` (clubs & venues)
- `fetch_standings()` → `standings` (table, form, home/away splits)
- `fetch_top_scorers()` → `top_scorers` (ranked goals & goals/90)
- `fetch_top_assists()` → `top_assists` (ranked assists, key passes & assists/90)
- `fetch_fixtures()` → `fixtures` (all scheduled/live/finished fixtures)
- `fetch_match_results()` → `fixtures` (completed results only: `FT`, `AET`, `PEN`)
- `fetch_players(page=1)` / `fetch_players_paginated(max_pages=3)` → `players` (quota-guarded pagination)
- `test_api_connection()` → checks `/status` on demand

Use the **Test API Connection** button inside **Data Insights** to verify your key and remaining quota after configuring `.env` or `.streamlit/secrets.toml`.

### Option B: Streamlit secrets (`.streamlit/secrets.toml`)

Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and populate the same keys. Streamlit secrets take precedence over `.env` when both exist.

### Historical CSV / Excel Datasets

Place `.csv`, `.xlsx`, or `.xls` files inside `data/raw/`. The sidebar and **Data Insights** page detect them automatically. Files inside `data/raw/` and `data/processed/` are excluded by `.gitignore`.

---

## Design System

Strict white-and-green palette:

| Token | Hex | Usage |
| --- | --- | --- |
| White | `#FFFFFF` | Primary background, cards, chart canvas |
| Primary Green | `#176B3A` | Brand mark, active navigation bar, KPI accents |
| Light Green | `#F3F8F2` | Empty states, active nav row, table headers |
| Secondary Green | `#2E8B57` | Chart accents, focus outlines, subtle labels |
| Dark Text | `#202820` | Headings, body text, metrics |
| Borders | `#E5EAE5` | Hairline dividers, card borders, gridlines |

---

## Development Roadmap

1. **Phase 1 (Complete):** Modular structure, white-and-green design system, 9-page navigation, empty states, API/cache/schema foundation.
2. **Phase 2:** Connect live football API provider and add interactive CSV/Excel upload and column mapping.
3. **Phase 3:** Build Overview, Player Analytics, Team Analytics, and League Insights charts using real data.
4. **Phase 4:** Implement Player Comparison, Performance Rankings, and Match Analysis views.
5. **Phase 5:** Add automated Pandas/NumPy analytical insights and export features.
