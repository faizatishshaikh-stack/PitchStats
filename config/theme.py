"""Strict white-and-green colour palette and design tokens for the platform."""

from __future__ import annotations

PALETTE = {
    "white": "#FFFFFF",
    "primary_green": "#176B3A",
    "light_green": "#F3F8F2",
    "secondary_green": "#2E8B57",
    "dark_text": "#202820",
    "border": "#E5EAE5",
    # Subtle derived neutral-green tones strictly within the brand aesthetic
    "muted_text": "#4D5A4D",
    "subtle_text": "#697669",
    "soft_border": "#D6E0D6",
}

# Ordered green-only colorway reserved for future Plotly visualizations.
PLOTLY_COLORWAY = [
    PALETTE["primary_green"],
    PALETTE["secondary_green"],
    "#4B9E6D",
    "#7BB894",
    "#202820",
    "#A6CEB6",
]

BORDER_RADIUS_PX = 4
CARD_PADDING = "1.1rem 1.25rem"
FONT_FAMILY = (
    "'Segoe UI', -apple-system, BlinkMacSystemFont, 'Helvetica Neue', Arial, sans-serif"
)
