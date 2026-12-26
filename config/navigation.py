"""Navigation registry defining the nine ordered platform sections."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class NavItem:
    """Metadata describing one sidebar navigation destination."""

    key: str
    label: str
    group: str
    icon: str
    description: str


DEFAULT_PAGE_KEY = "overview"

NAV_ITEMS: tuple[NavItem, ...] = (
    NavItem(
        key="overview",
        label="Overview Dashboard",
        group="Core",
        icon=":material/dashboard:",
        description="Executive workspace summary, data readiness, and platform snapshot.",
    ),
    NavItem(
        key="player_analytics",
        label="Player Analytics",
        group="Core",
        icon=":material/person:",
        description="Individual player output, minutes played, efficiency, and positional profiles.",
    ),
    NavItem(
        key="team_analytics",
        label="Team Analytics",
        group="Core",
        icon=":material/shield:",
        description="Club-level attacking, defensive, possession, and tactical metrics.",
    ),
    NavItem(
        key="player_comparison",
        label="Player Comparison",
        group="Core",
        icon=":material/compare_arrows:",
        description="Side-by-side statistical benchmarking across selected players.",
    ),
    NavItem(
        key="league_insights",
        label="League Insights",
        group="Competitions",
        icon=":material/bar_chart:",
        description="Competition-wide distributions, standings context, and macro trends.",
    ),
    NavItem(
        key="performance_rankings",
        label="Performance Rankings",
        group="Competitions",
        icon=":material/leaderboard:",
        description="Sortable leaderboards with minimum-minutes and positional filters.",
    ),
    NavItem(
        key="match_analysis",
        label="Match Analysis",
        group="Competitions",
        icon=":material/sports_soccer:",
        description="Fixture-level breakdowns, shot profiles, and team match timelines.",
    ),
    NavItem(
        key="data_insights",
        label="Data Insights",
        group="Platform",
        icon=":material/database:",
        description="Dataset/API connection status, schema readiness, and analytical notes.",
    ),
    NavItem(
        key="about",
        label="About Project",
        group="Platform",
        icon=":material/info:",
        description="Architecture overview, methodology, technology stack, and roadmap.",
    ),
)

NAV_BY_KEY: dict[str, NavItem] = {item.key: item for item in NAV_ITEMS}
NAV_BY_LABEL: dict[str, NavItem] = {item.label: item for item in NAV_ITEMS}
NAV_LABELS: list[str] = [item.label for item in NAV_ITEMS]
