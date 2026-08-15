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
from rich.console import Console
from rich.style import Style
from rich.theme import Theme

# Central Rich Console Instance
console = Console()

# ANSI escape codes for styling
# TrueColor RGB for Grey (Top Half) and Dark Yellow (Bottom Half)
GREY = "\033[38;2;128;128;128m"
DARK_YELLOW = "\033[38;2;180;140;0m"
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


def print_two_tone_banner(text: str = "PASSBOX", spacing: int = 2) -> None:
    """
    Renders text by converting a 2D binary grid into Unicode Braille patterns
    with a dual-tone split (Grey upper half, Dark Yellow lower half).
    Centering is dynamically applied based on terminal size.
    """
    if sys.stdout and hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass

    text = text.upper()
    dot_height = 28
    char_width = 16
    spacer = " " * spacing

    # Braille 2x4 bit positioning weights
    braille_weights = [
        [0x01, 0x08],  # Row 0: dot 1, dot 4
        [0x02, 0x10],  # Row 1: dot 2, dot 5
        [0x04, 0x20],  # Row 2: dot 3, dot 6
        [0x40, 0x80],  # Row 3: dot 7, dot 8
    ]

    total_lines = dot_height // 4  # Total output lines = 7
    split_line_idx = total_lines // 2  # Top 3 lines grey, bottom 4 lines dark yellow

    # Get terminal width for horizontal centering
    try:
        term_width = shutil.get_terminal_size(fallback=(80, 24)).columns
    except Exception:
        term_width = 80

    # Calculate exact unstyled string length for centering
    num_chars = sum(1 for char in text if char in BITROSTER)
    cells_per_char = char_width // 2  # 8 Braille characters per glyph
    visual_len = (num_chars * cells_per_char) + (max(0, num_chars - 1) * spacing)
    left_padding = max(0, (term_width - visual_len) // 2)
    pad_str = " " * left_padding

    _safe_print()
    # Outer loop: steps down 4 dot rows per terminal line
    for line_idx, row_start in enumerate(range(0, dot_height, 4)):
        # Select color based on vertical split position
        color = GREY if line_idx < split_line_idx else DARK_YELLOW
        rendered_chars = []

        # Middle loop: processes each glyph horizontally
        for char in text:
            if char not in BITROSTER:
                continue
            matrix = BITROSTER[char]
            glyph_slice = ""

            # Inner loop: steps across 2 dot columns per Braille cell
            for col_start in range(0, char_width, 2):
                byte_code = 0

                # Bitwise packing loop: encodes 2x4 dots into 1 character byte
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

                # Map to Unicode Braille Pattern plane (0x2800)
                glyph_slice += chr(0x2800 + byte_code)

            rendered_chars.append(glyph_slice)

        # Output the compiled scanline with the respective tone and centering padding
        _safe_print(f"{pad_str}{BOLD}{color}{spacer.join(rendered_chars)}{RESET}")
    _safe_print()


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
