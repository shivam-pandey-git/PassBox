"""
UI Theme & Styling Module for PassBox (`passbox.ui.theme`).

Centralizes all terminal aesthetics, color palettes, Rich styles, icons,
and banner templates into a single dedicated module. All presentation layers
reference these tokens rather than hardcoding colors directly.

Connections:
  - Imported by `passbox.terminal` and `passbox.ui.formatters` for unified styling.
"""

from rich.console import Console
from rich.style import Style
from rich.theme import Theme

# Central Rich Console Instance
console = Console()

# Color Palette Tokens
COLOR_PRIMARY = "cyan"
COLOR_SECONDARY = "magenta"
COLOR_SUCCESS = "bright_green"
COLOR_WARNING = "yellow"
COLOR_ERROR = "red"
COLOR_MUTED = "white"

# Rich Styles
STYLE_PRIMARY = Style(color=COLOR_PRIMARY, bold=True)
STYLE_SECONDARY = Style(color=COLOR_SECONDARY, bold=True)
STYLE_SUCCESS = Style(color=COLOR_SUCCESS, bold=True)
STYLE_WARNING = Style(color=COLOR_WARNING, bold=True)
STYLE_ERROR = Style(color=COLOR_ERROR, bold=True)
STYLE_MUTED = Style(dim=True)

# Password Rating Badge Styles
STYLE_RATING_WEAK = Style(color="red", bold=True)
STYLE_RATING_MEDIUM = Style(color="yellow", bold=True)
STYLE_RATING_STRONG = Style(color="green", bold=True)
STYLE_RATING_VERY_STRONG = Style(color="bright_green", bold=True)

# Custom Rich Theme Dictionary
PASSBOX_THEME = Theme({
    "primary": COLOR_PRIMARY,
    "secondary": COLOR_SECONDARY,
    "success": COLOR_SUCCESS,
    "warning": COLOR_WARNING,
    "error": COLOR_ERROR,
})

# Reusable Icons
ICON_VAULT = "🔐"
ICON_ADD = "➕"
ICON_VIEW = "👁️"
ICON_SEARCH = "🔍"
ICON_AUDIT = "🛡️"
ICON_CATEGORY = "📁"
ICON_EXPORT = "💾"
ICON_IMPORT = "📥"
ICON_KEY = "🔑"
ICON_BACK = "🔙"
ICON_SUCCESS = "✓"
ICON_WARNING = "⚠️"
ICON_ERROR = "❌"
