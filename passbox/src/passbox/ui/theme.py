"""
UI Theme & Styling Module for PassBox (`passbox.ui.theme`).

Centralizes all terminal aesthetics, color palettes, Rich styles, icons,
and banner templates into a single dedicated module. All presentation layers
reference these tokens rather than hardcoding colors directly.

Connections:
  - Imported by `passbox.terminal` and `passbox.ui.formatters` for unified styling.
"""

import sys
import os
import shutil
from typing import Optional
from rich.console import Console
from rich.style import Style
from rich.theme import Theme

# Central Rich Console Instance
console = Console()

# ANSI escape codes for styling
# TrueColor RGB for Slate (Top Half) and Cobalt Blue (Bottom Half)
BANNER_TOP_COLOR = "\033[38;2;71;85;105m"
BANNER_BOTTOM_COLOR = "\033[38;2;37;99;235m"
BANNER_SUBTITLE_COLOR = "\033[38;2;100;116;139m"
GREY = BANNER_TOP_COLOR
DARK_YELLOW = BANNER_BOTTOM_COLOR
BOLD = "\033[1m"
RESET = "\033[0m"

# 28-row x 16-col high-density dot matrix definitions
BITROSTER = {
    "P": [
        [
            1 if (c < 4 or r < 4 or (r < 16 and c >= 12) or (12 <= r < 16)) else 0
            for c in range(16)
        ]
        for r in range(28)
    ],
    "A": [
        [
            1
            if (
                c < 4
                or c >= 12
                or r < 4
                or (12 <= r < 16)
                or (r < 8 and (c < 4 or c >= 12))
            )
            else 0
            for c in range(16)
        ]
        for r in range(28)
    ],
    "S": [
        [
            1
            if (
                r < 4
                or (12 <= r < 16)
                or r >= 24
                or (r < 14 and c < 4)
                or (r >= 14 and c >= 12)
            )
            else 0
            for c in range(16)
        ]
        for r in range(28)
    ],
    "B": [
        [
            1
            if (
                c < 4
                or r < 4
                or (12 <= r < 16)
                or r >= 24
                or (r < 14 and c >= 12)
                or (r >= 14 and c >= 12)
            )
            else 0
            for c in range(16)
        ]
        for r in range(28)
    ],
    "O": [
        [
            1 if (c < 4 or c >= 12 or r < 4 or r >= 24) else 0
            for c in range(16)
        ]
        for r in range(28)
    ],
    "X": [
        [
            1
            if (abs(c - (r * 16 // 28)) < 3 or abs((15 - c) - (r * 16 // 28)) < 3)
            else 0
            for c in range(16)
        ]
        for r in range(28)
    ],
}


def _safe_print(text_str: str = "") -> None:
    """Print string safely handling Windows console encoding fallbacks."""
    try:
        print(text_str)
    except UnicodeEncodeError:
        try:
            sys.stdout.buffer.write((text_str + "\n").encode("utf-8", errors="replace"))
            sys.stdout.buffer.flush()
        except Exception:
            pass


SUBTITLE_TEXT = "Secure Password Generator & Manager"

# Micro 2-line ASCII block logo for compact viewports (< 72 columns)
MICRO_BLOCK_LOGO = [
    "█▀█ ▄▀█ █▀ █▀ █▄▄ █▀█ ▀▄▀",
    "█▀▀ █▀█ ▄█ ▄█ █▄█ █▄█ █ █",
]


def get_header_ansi(
    term_width: Optional[int] = None, text: str = "PASSBOX", spacing: int = 2
) -> str:
    """
    Generate the ANSI-formatted PassBox header string dynamically sized for term_width.

    - Large viewports (>= 72 cols): 7-line high-density two-tone Braille logo.
    - Narrow viewports (< 72 cols): 2-line micro block ASCII logo.
    - All viewports: Centered subtitle 'Secure Password Generator & Manager'.
    """
    if term_width is None:
        try:
            from prompt_toolkit.application.current import get_app
            app = get_app()
            term_width = app.output.get_size().columns
        except Exception:
            term_width = shutil.get_terminal_size(fallback=(80, 24)).columns

    text = text.upper()
    lines = []

    # RESPONSIVE FALLBACK: Compact 2-line block logo if viewport is narrow
    if term_width < 72:
        for idx, line in enumerate(MICRO_BLOCK_LOGO):
            color = BANNER_TOP_COLOR if idx == 0 else BANNER_BOTTOM_COLOR
            pad_left = max(0, (term_width - len(line)) // 2)
            pad_str = " " * pad_left
            lines.append(f"{pad_str}{BOLD}{color}{line}{RESET}")
    else:
        # FULL BANNER: High-density 7-line Braille pattern
        dot_height = 28
        char_width = 16
        spacer = " " * spacing

        braille_weights = [
            [0x01, 0x08],  # Row 0: dot 1, dot 4
            [0x02, 0x10],  # Row 1: dot 2, dot 5
            [0x04, 0x20],  # Row 2: dot 3, dot 6
            [0x40, 0x80],  # Row 3: dot 7, dot 8
        ]

        total_lines = dot_height // 4
        split_line_idx = total_lines // 2

        num_chars = sum(1 for char in text if char in BITROSTER)
        cells_per_char = char_width // 2
        visual_len = (num_chars * cells_per_char) + (max(0, num_chars - 1) * spacing)
        left_padding = max(0, (term_width - visual_len) // 2)
        pad_str = " " * left_padding

        for line_idx, row_start in enumerate(range(0, dot_height, 4)):
            color = BANNER_TOP_COLOR if line_idx < split_line_idx else BANNER_BOTTOM_COLOR
            rendered_chars = []

            for char in text:
                if char not in BITROSTER:
                    continue
                matrix = BITROSTER[char]
                glyph_slice = ""

                for col_start in range(0, char_width, 2):
                    byte_code = 0
                    for dy in range(4):
                        for dx in range(2):
                            y = row_start + dy
                            x = col_start + dx
                            if (
                                y < dot_height
                                and x < char_width
                                and matrix[y][x] == 1
                            ):
                                byte_code |= braille_weights[dy][dx]

                    glyph_slice += chr(0x2800 + byte_code)

                rendered_chars.append(glyph_slice)

            lines.append(f"{pad_str}{BOLD}{color}{spacer.join(rendered_chars)}{RESET}")

    # Subtitle: Centered across all viewports
    sub_padding = max(0, (term_width - len(SUBTITLE_TEXT)) // 2)
    sub_pad_str = " " * sub_padding
    lines.append(f"{sub_pad_str}{BANNER_SUBTITLE_COLOR}{SUBTITLE_TEXT}{RESET}")

    return "\n" + "\n".join(lines) + "\n"


def print_two_tone_banner(text: str = "PASSBOX", spacing: int = 2) -> None:
    """Print the responsive two-tone header banner safely to stdout."""
    if sys.stdout and hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass
    _safe_print(get_header_ansi(text=text, spacing=spacing))


def get_header_formatted_text(text: str = "PASSBOX"):
    """Return prompt_toolkit ANSI FormattedText object dynamically evaluated on each redraw."""
    from prompt_toolkit.formatted_text import ANSI
    return ANSI(get_header_ansi(text=text))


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
