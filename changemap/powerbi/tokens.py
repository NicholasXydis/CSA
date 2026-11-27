from ..config import (
    ACCENT,
    CANVAS,
    CRITICAL,
    DIVERGING,
    GOOD,
    INK,
    MUTED,
    PALETTE,
    QUIET,
    RULE,
)

FONT = "'Segoe UI', wf_segoe-ui_normal, helvetica, arial, sans-serif"
FONT_SEMIBOLD = "'Segoe UI Semibold', wf_segoe-ui_semibold, helvetica, arial, sans-serif"

WIDTH, HEIGHT = 1280, 720
MARGIN, GUTTER, PAD, RADIUS = 24, 16, 20, 14
NAV = (MARGIN, 16, WIDTH - 2 * MARGIN, 48)
TITLE_TOP, SUBTITLE_TOP = 84, 118
CONTENT_TOP, CONTENT_BOTTOM = 158, 684
TILE_HEIGHT = 124
CHART_TOP = CONTENT_TOP + TILE_HEIGHT + GUTTER
FOOTER_TOP = 692
CONTENT_WIDTH = WIDTH - 2 * MARGIN

TYPE = {"value": 18.0, "page_title": 16.5, "card_title": 10.5, "body": 10.0, "label": 9.0, "meta": 8.0, "footer": 7.5}

COLORS = {
    "canvas": CANVAS, "surface": "#FFFFFF", "ink": INK, "muted": MUTED, "accent": ACCENT, "accent_ink": GOOD,
    "quiet": QUIET, "good": GOOD, "good_bg": "#DCEDEC", "bad": CRITICAL, "bad_bg": "#F8E7E4", "plain_bg": "#EBF2F2",
    "tint": "#E2F0EF", "edge": RULE, "grid": "#EBF2F2", "shadow": "#123434",
}
SCALE = [color for _, color in DIVERGING]
TONES = {"good": (COLORS["good"], COLORS["good_bg"]), "bad": (COLORS["bad"], COLORS["bad_bg"]),
         "plain": (COLORS["muted"], COLORS["plain_bg"])}

__all__ = [
    "CHART_TOP",
    "COLORS",
    "CONTENT_BOTTOM",
    "CONTENT_TOP",
    "CONTENT_WIDTH",
    "FONT",
    "FONT_SEMIBOLD",
    "FOOTER_TOP",
    "GUTTER",
    "HEIGHT",
    "MARGIN",
    "NAV",
    "PAD",
    "PALETTE",
    "RADIUS",
    "SCALE",
    "SUBTITLE_TOP",
    "TILE_HEIGHT",
    "TITLE_TOP",
    "TONES",
    "TYPE",
    "WIDTH",
]
