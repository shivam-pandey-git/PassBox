"""
Interactive UI Widgets & Keyboard Handlers for PassBox (`passbox.ui.widgets`).

Provides cross-platform interactive widgets powered by Rich Live:
  - `get_key`: Cross-platform non-blocking keypress capture (Windows msvcrt / Unix termios).
  - `interactive_strength_selector`: Horizontal arrow-key strength selector.
  - `interactive_length_slider`: Horizontal arrow-key slider for password length.
  - `interactive_pin_slider`: Horizontal selector for numeric PIN lengths.
  - `pause_prompt`: Pause terminal execution until Enter is pressed.
"""

import os
import sys
from typing import Dict, Any, Optional
from rich.panel import Panel
from rich.text import Text
from rich.align import Align
from rich.live import Live

from passbox.ui.theme import console


def get_key() -> str:
    """
    Read a single keypress in a cross-platform manner.

    Supports Windows (msvcrt) and Unix (termios/tty) systems.
    Returns normalized keys: 'LEFT', 'RIGHT', 'UP', 'DOWN', 'ENTER', 'ESC', or character string.
    """
    if os.name == "nt":
        import msvcrt
        ch = msvcrt.getch()
        if ch in (b"\x00", b"\xe0"):
            ch2 = msvcrt.getch()
            if ch2 == b"K":  # Left arrow
                return "LEFT"
            elif ch2 == b"M":  # Right arrow
                return "RIGHT"
            elif ch2 == b"H":  # Up arrow
                return "UP"
            elif ch2 == b"P":  # Down arrow
                return "DOWN"
        elif ch in (b"\r", b"\n"):
            return "ENTER"
        elif ch == b"\x03":  # Ctrl+C
            raise KeyboardInterrupt
        elif ch == b"\x1b":  # ESC
            return "ESC"
        char_str = ch.decode("utf-8", errors="ignore")
        if char_str in ("a", "A", "-"):
            return "LEFT"
        elif char_str in ("d", "D", "+", "="):
            return "RIGHT"
        return char_str
    else:
        import tty
        import termios
        fd = sys.stdin.fileno()
        old_settings = termios.tcgetattr(fd)
        try:
            tty.setraw(fd)
            raw_ch = sys.stdin.read(1)
            if raw_ch == "\x1b":
                ch2 = sys.stdin.read(2)
                if ch2 in ("[D", "OD"):
                    return "LEFT"
                elif ch2 in ("[C", "OC"):
                    return "RIGHT"
                elif ch2 in ("[A", "OA"):
                    return "UP"
                elif ch2 in ("[B", "OB"):
                    return "DOWN"
                return "ESC"
            elif raw_ch in ("\r", "\n"):
                return "ENTER"
            elif raw_ch == "\x03":
                raise KeyboardInterrupt
            elif raw_ch in ("a", "A", "-"):
                return "LEFT"
            elif raw_ch in ("d", "D", "+", "="):
                return "RIGHT"
            return raw_ch
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)


def pause_prompt(message: str = "Press Enter to continue...") -> None:
    """Pause execution until user presses Enter."""
    try:
        input(f"\n{message}")
    except (KeyboardInterrupt, EOFError):
        pass
    console.print()


def interactive_strength_selector(default_idx: int = 2) -> Dict[str, Any]:
    """
    Display an interactive horizontal strength selector using Arrow keys.

    Options:
      0: Low    (Lowercase + Numbers)
      1: Medium (Uppercase + Lowercase + Numbers)
      2: High   (Uppercase + Lowercase + Numbers + Symbols) [Default]
    """
    current_idx = default_idx

    steps = [
        {
            "name": "Low",
            "desc": "Lowercase (a-z) + Numbers (0-9)",
            "include_lowercase": True,
            "include_uppercase": False,
            "include_numbers": True,
            "include_symbols": False,
        },
        {
            "name": "Medium",
            "desc": "Uppercase (A-Z) + Lowercase (a-z) + Numbers (0-9)",
            "include_lowercase": True,
            "include_uppercase": True,
            "include_numbers": True,
            "include_symbols": False,
        },
        {
            "name": "High",
            "desc": "Uppercase + Lowercase + Numbers + Symbols (!@#$)",
            "include_lowercase": True,
            "include_uppercase": True,
            "include_numbers": True,
            "include_symbols": True,
        },
    ]

    def _render_strength_panel(idx: int) -> Panel:
        labels = []
        for i, step in enumerate(steps):
            if i == idx:
                labels.append(f"[bold green][ ● {step['name']} ][/bold green]")
            else:
                labels.append(f"[dim][ {step['name']} ][/dim]")

        selector_bar = " ── ".join(labels)
        current_desc = steps[idx]["desc"]

        full_markup = (
            f"[bold cyan]Strength:[/bold cyan] {selector_bar}\n\n"
            f"[yellow]Character Composition:[/yellow] [bold white]{current_desc}[/bold white]\n\n"
            f"[italic dim cyan]Use ← / → Arrow keys to select strength, Enter to confirm.[/italic dim cyan]"
        )

        return Panel(
            Align.center(full_markup),
            title="SELECT PASSWORD STRENGTH",
            border_style="cyan",
            padding=(1, 2),
        )

    with Live(_render_strength_panel(current_idx), console=console, transient=True, auto_refresh=False) as live:
        while True:
            live.update(_render_strength_panel(current_idx), refresh=True)
            try:
                key = get_key()
            except Exception:
                break

            if key == "LEFT":
                current_idx = max(0, current_idx - 1)
            elif key == "RIGHT":
                current_idx = min(len(steps) - 1, current_idx + 1)
            elif key in ("ENTER", "ESC"):
                break

    return steps[current_idx]


def interactive_length_slider(min_val: int = 6, max_val: int = 64, default_val: int = 12) -> int:
    """
    Display an interactive horizontal slider for selecting password length.

    Allows user to slide left/right with Left/Right Arrow keys, and press Enter to confirm.
    """
    current_val = default_val

    def _render_slider_panel(val: int) -> Panel:
        fraction = (val - min_val) / (max_val - min_val)
        bar_len = 30
        pos = int(fraction * (bar_len - 1))
        pos = max(0, min(bar_len - 1, pos))
        left_track = "─" * pos
        right_track = "─" * (bar_len - 1 - pos)

        text = Text()
        text.append("Length: ", style="bold cyan")
        text.append(f"[ {val:2d} ] ", style="bold yellow")
        text.append(left_track, style="cyan")
        text.append("●", style="bold green")
        text.append(right_track, style="dim white")
        text.append(f" (Min: {min_val}, Max: {max_val})\n\n", style="dim white")
        text.append("Use ← / → Arrow keys to adjust length, Enter to confirm.", style="italic dim cyan")

        return Panel(
            Align.center(text),
            title="SELECT PASSWORD LENGTH",
            border_style="cyan",
            padding=(1, 2),
        )

    with Live(_render_slider_panel(current_val), console=console, transient=True, auto_refresh=False) as live:
        while True:
            live.update(_render_slider_panel(current_val), refresh=True)
            try:
                key = get_key()
            except Exception:
                break

            if key == "LEFT":
                current_val = max(min_val, current_val - 1)
            elif key == "RIGHT":
                current_val = min(max_val, current_val + 1)
            elif key == "UP":
                current_val = min(max_val, current_val + 5)
            elif key == "DOWN":
                current_val = max(min_val, current_val - 5)
            elif key in ("ENTER", "ESC"):
                break

    return current_val


def interactive_pin_slider(default_len: int = 4) -> int:
    """
    Display an interactive horizontal selector for PIN length (4, 6, or 8 digits).

    Allows user to slide left/right with Left/Right Arrow keys, and press Enter to confirm.
    """
    options = [4, 6, 8]
    current_idx = options.index(default_len) if default_len in options else 0

    def _render_pin_panel(idx: int) -> Panel:
        labels = []
        for i, val in enumerate(options):
            if i == idx:
                labels.append(f"[bold green][ ● {val} Digits ][/bold green]")
            else:
                labels.append(f"[dim][ {val} Digits ][/dim]")

        selector_bar = " ── ".join(labels)
        current_val = options[idx]

        full_markup = (
            f"[bold cyan]PIN Length:[/bold cyan] {selector_bar}\n\n"
            f"[yellow]PIN Type:[/yellow] [bold white]{current_val}-Digit Numeric PIN (0-9)[/bold white]\n\n"
            f"[italic dim cyan]Use ← / → Arrow keys to select length, Enter to confirm.[/italic dim cyan]"
        )

        return Panel(
            Align.center(full_markup),
            title="SELECT PIN LENGTH",
            border_style="cyan",
            padding=(1, 2),
        )

    with Live(_render_pin_panel(current_idx), console=console, transient=True, auto_refresh=False) as live:
        while True:
            live.update(_render_pin_panel(current_idx), refresh=True)
            try:
                key = get_key()
            except Exception:
                break

            if key == "LEFT":
                current_idx = max(0, current_idx - 1)
            elif key == "RIGHT":
                current_idx = min(len(options) - 1, current_idx + 1)
            elif key in ("ENTER", "ESC"):
                break

    return options[current_idx]


def create_header_window():
    """
    Create a prompt_toolkit Window control that dynamically renders the responsive
    PassBox header and subtitle in real-time as the terminal window is resized.
    """
    from prompt_toolkit.layout.containers import Window
    from prompt_toolkit.layout.controls import FormattedTextControl
    from passbox.ui.theme import get_header_formatted_text

    return Window(
        content=FormattedTextControl(get_header_formatted_text),
        dont_extend_height=True,
    )


def get_footer_formatted_text(
    status_left: Optional[str] = None, hotkey_text: Optional[str] = None
):
    """
    Generate dynamic prompt_toolkit FormattedText tokens for the responsive footer.

    - Wide viewports (>= 78 cols): Split status line (Left status pill + Right hotkeys).
    - Medium viewports (50-77 cols): Compact status line.
    - Narrow viewports (< 50 cols): Centered minimal hotkey line.
    """
    import shutil
    try:
        from prompt_toolkit.application.current import get_app
        term_width = get_app().output.get_size().columns
    except Exception:
        term_width = shutil.get_terminal_size(fallback=(80, 24)).columns

    default_left = status_left or " ● VAULT UNLOCKED (0600) "
    default_right = hotkey_text or " [↑/↓] Navigate  •  [Enter] Select  •  [1-5] Jump  •  [q] Exit "

    if term_width >= 78:
        gap = max(1, term_width - len(default_left) - len(default_right))
        return [
            ("class:status_left", default_left),
            ("class:status_bg", " " * gap),
            ("class:status_right", default_right),
        ]
    elif term_width >= 50:
        compact_left = " ● 0600 "
        compact_right = " [↑/↓] Move  •  [Enter] Select  •  [q] Quit "
        gap = max(1, term_width - len(compact_left) - len(compact_right))
        return [
            ("class:status_left", compact_left),
            ("class:status_bg", " " * gap),
            ("class:status_right", compact_right),
        ]
    else:
        minimal_text = " [↑/↓] Move  [Enter] Go  [q] Exit "
        pad = max(0, (term_width - len(minimal_text)) // 2)
        trailing = max(0, term_width - pad - len(minimal_text))
        return [
            ("class:status_bg", " " * pad),
            ("class:status_right", minimal_text),
            ("class:status_bg", " " * trailing),
        ]


def create_footer_window(
    status_left: Optional[str] = None, hotkey_text: Optional[str] = None
):
    """
    Create a prompt_toolkit Window control for the responsive footer fixed at bottom.
    """
    from prompt_toolkit.layout.containers import Window
    from prompt_toolkit.layout.controls import FormattedTextControl

    def _render():
        return get_footer_formatted_text(status_left=status_left, hotkey_text=hotkey_text)

    return Window(
        content=FormattedTextControl(_render),
        height=1,
        dont_extend_height=True,
    )


