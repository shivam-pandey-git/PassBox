"""
Shared TUI Layout, Card, and Form Components (`passbox.ui.components`).

Centralizes responsive terminal sizing, framed border rendering, card chrome,
text truncation, and shared credential form screens used across PassBox flows.
"""

import shutil
from typing import Any, Callable, Dict, List, Optional, Tuple
from prompt_toolkit.application.current import get_app as _default_get_app
from prompt_toolkit.key_binding import KeyBindings
from prompt_toolkit.layout.controls import FormattedTextControl
from prompt_toolkit.utils import get_cwidth

from passbox.generator import STANDARD_SYMBOLS, generate_password

CATEGORIES = [
    "NONE",
    "Social Media",
    "Banking & Financial",
    "Work & Email",
    "ATM / UPI PIN",
    "Device",
    "Other / Personal",
]


def get_terminal_dimensions(
    app_getter: Optional[Callable[[], Any]] = None,
) -> Tuple[int, int]:
    """Return current (columns, rows) from prompt_toolkit or OS fallback."""
    getter = app_getter or _default_get_app
    try:
        size = getter().output.get_size()
        return size.columns, size.rows
    except Exception:
        size = shutil.get_terminal_size(fallback=(80, 24))
        return size.columns, size.lines


def compute_body_padding(
    term_width: int, term_height: int, content_rows: int
) -> Tuple[int, int, int]:
    """Compute (inner_w, pad_top, pad_bottom) for a framed body view."""
    inner_w = max(10, term_width - 2)
    header_rows = 10 if term_width >= 72 else 5
    footer_rows = 3
    available_body_rows = max(content_rows, term_height - header_rows - footer_rows)
    extra_rows = max(0, available_body_rows - content_rows)
    pad_top = extra_rows // 2
    pad_bottom = extra_rows - pad_top
    return inner_w, pad_top, pad_bottom


def compute_card_geometry(
    inner_w: int, min_w: int = 52, max_w: int = 96, ratio: float = 0.82
) -> Tuple[int, int, str, int]:
    """Compute centered card geometry: (card_w, pad_l, indent, box_inner_w)."""
    card_w = min(inner_w - 4, max(min_w, min(max_w, int(inner_w * ratio))))
    pad_l = max(0, (inner_w - card_w) // 2)
    indent = " " * pad_l
    box_inner_w = card_w - 2
    return card_w, pad_l, indent, box_inner_w


def make_box_row(left_str: str, right_str: str, target_w: int) -> str:
    """Format a left/right-aligned row clipped safely to target_w display columns."""
    cw_l = get_cwidth(left_str)
    cw_r = get_cwidth(right_str)
    if cw_l + cw_r > target_w:
        while left_str and get_cwidth(left_str) + cw_r > target_w:
            left_str = left_str[:-1]
        cw_l = get_cwidth(left_str)
    gap = max(0, target_w - cw_l - cw_r)
    return left_str + (" " * gap) + right_str


def truncate_cwidth(text: str, max_width: int, from_start: bool = False) -> str:
    """Truncate text with '...' so its display width fits within max_width."""
    if max_width <= 3:
        return text[: max(0, max_width)]
    if get_cwidth(text) <= max_width:
        return text
    if from_start:
        trimmed = text
        while trimmed and get_cwidth(trimmed) > max_width - 3:
            trimmed = trimmed[1:]
        return "..." + trimmed
    trimmed = text
    while trimmed and get_cwidth(trimmed) > max_width - 3:
        trimmed = trimmed[:-1]
    return trimmed + "..."


def card_chrome_lines(title: str, box_inner_w: int) -> Tuple[str, str, str, str]:
    """Build (box_top, box_div, box_bot, empty_row) strings for a card."""
    top_title = f"── {title} "
    box_top = "┌" + top_title + ("─" * max(0, box_inner_w - get_cwidth(top_title))) + "┐"
    box_div = "├" + ("─" * box_inner_w) + "┤"
    box_bot = "└" + ("─" * box_inner_w) + "┘"
    empty_row = "│" + (" " * box_inner_w) + "│"
    return box_top, box_div, box_bot, empty_row


def append_blank_frame_rows(
    tokens: List[Tuple[str, str]], count: int, inner_w: int
) -> None:
    """Append `count` empty framed rows with outer border pipes."""
    spacer = " " * inner_w
    for _ in range(count):
        tokens.append(("class:border", "|"))
        tokens.append(("", spacer))
        tokens.append(("class:border", "|\n"))


def append_card_chrome(
    tokens: List[Tuple[str, str]],
    line_str: str,
    inner_w: int,
    pad_l: int,
    indent: str,
) -> None:
    """Append a full-width card border/spacer line inside the outer frame."""
    cw = get_cwidth(line_str)
    pad_r = max(0, inner_w - pad_l - cw)
    tokens.append(("class:border", "|"))
    tokens.append(("", indent + line_str + (" " * pad_r)))
    tokens.append(("class:border", "|\n"))


def append_card_row(
    tokens: List[Tuple[str, str]],
    left_str: str,
    right_str: str,
    card_w: int,
    box_inner_w: int,
    inner_w: int,
    pad_l: int,
    indent: str,
    style: str,
) -> None:
    """Append a styled content row inside a bordered card."""
    row_inside = make_box_row(left_str, right_str, box_inner_w)
    pad_r = max(0, inner_w - pad_l - card_w)
    tokens.append(("class:border", "|"))
    tokens.append(("", indent + "│"))
    tokens.append((style, row_inside))
    tokens.append(("", "│" + (" " * pad_r)))
    tokens.append(("class:border", "|\n"))


def append_centered_notice(
    tokens: List[Tuple[str, str]],
    message: str,
    inner_w: int,
    style: str = "class:selected_badge",
) -> None:
    """Append a centered notice line inside the frame, or a blank row if empty."""
    tokens.append(("class:border", "|"))
    if message:
        msg_cw = get_cwidth(message)
        pad = max(0, (inner_w - msg_cw) // 2)
        rem = max(0, inner_w - pad - msg_cw)
        tokens.append(("", " " * pad))
        tokens.append((style, message))
        tokens.append(("", " " * rem))
    else:
        tokens.append(("", " " * inner_w))
    tokens.append(("class:border", "|\n"))


def render_credential_form_screen(
    *,
    title: str,
    subtitle: str,
    status_left: str,
    save_label: str,
    initial_site: str = "",
    initial_username: str = "",
    initial_category: Optional[str] = None,
    initial_password: str = "",
    initial_notes: str = "",
    gen_notice: str = "✓ Generated fresh secure password!",
) -> Optional[Dict[str, str]]:
    """
    Shared interactive Add/Edit Credential Form inside the PassBox frame.

    Returns a dictionary with keys ``site_name``, ``username``, ``category``,
    ``password``, and ``notes`` on save, or ``None`` if cancelled.
    """
    from passbox.ui.app import create_passbox_app

    cat_idx = CATEGORIES.index(initial_category) if initial_category in CATEGORIES else 0
    form_data: Dict[str, Any] = {
        "site": "" if initial_site == "NONE" else initial_site,
        "username": "" if initial_username == "NONE" else initial_username,
        "category_idx": cat_idx,
        "password": "" if initial_password == "NONE" else initial_password,
        "notes": "" if initial_notes == "NONE" else initial_notes,
    }

    active_field = [0]  # 0: site, 1: username, 2: category, 3: password, 4: notes, 5: buttons
    action_btn_idx = [0]  # 0: Save, 1: Roll Key, 2: Cancel
    last_notice = [""]

    text_fields = [
        (0, "site", "1. 🌐 Service Name :"),
        (1, "username", "2. 👤 Username/Email:"),
        (3, "password", "4. 🔑 Password Key  :"),
        (4, "notes", "5. 📝 Notes / Info  :"),
    ]

    def get_form_formatted_text():
        term_width, term_height = get_terminal_dimensions()
        inner_w, pad_top, pad_bottom = compute_body_padding(term_width, term_height, 15)
        card_w, pad_l, indent, box_inner_w = compute_card_geometry(inner_w)
        box_top, box_div, box_bot, _ = card_chrome_lines(title, box_inner_w)
        box_sub = "│" + make_box_row(subtitle, "", box_inner_w) + "│"

        tokens: List[Tuple[str, str]] = []
        append_blank_frame_rows(tokens, pad_top, inner_w)
        for line in (box_top, box_sub, box_div):
            append_card_chrome(tokens, line, inner_w, pad_l, indent)

        val_w = max(18, box_inner_w - 28)

        def _render_text_row(field_idx: int, key: str, label: str) -> None:
            is_active = active_field[0] == field_idx
            cursor = " ▶ " if is_active else "   "
            disp = truncate_cwidth(str(form_data[key]), val_w, from_start=True)
            append_card_row(
                tokens,
                f"{cursor}{label}",
                f"[{disp:<{val_w}}]",
                card_w,
                box_inner_w,
                inner_w,
                pad_l,
                indent,
                "class:selected_bar" if is_active else "class:unselected_title",
            )

        _render_text_row(*text_fields[0])
        _render_text_row(*text_fields[1])

        # Category dial (row 2)
        cat_str = CATEGORIES[form_data["category_idx"]]
        is_cat = active_field[0] == 2
        c_cat = " ▶ " if is_cat else "   "
        cat_disp = f"◄ [ {cat_str} ] ►" if is_cat else f"  [ {cat_str} ]  "
        append_card_row(
            tokens,
            f"{c_cat}3. 📁 Category Dial  :",
            cat_disp,
            card_w,
            box_inner_w,
            inner_w,
            pad_l,
            indent,
            "class:selected_bar" if is_cat else "class:unselected_title",
        )

        _render_text_row(*text_fields[2])
        _render_text_row(*text_fields[3])

        append_card_chrome(tokens, box_div, inner_w, pad_l, indent)

        # Action Buttons (row 5)
        is_btns = active_field[0] == 5
        btn_0 = f"● [ 💾 {save_label} ]" if (is_btns and action_btn_idx[0] == 0) else f"[ 💾 {save_label} ]"
        btn_1 = "● [ 🎲 Roll Key ]" if (is_btns and action_btn_idx[0] == 1) else "[ 🎲 Roll Key ]"
        btn_2 = "● [ ↩ Cancel ]" if (is_btns and action_btn_idx[0] == 2) else "[ ↩ Cancel ]"
        append_card_row(
            tokens,
            f"  {btn_0}     {btn_1}     {btn_2}",
            "",
            card_w,
            box_inner_w,
            inner_w,
            pad_l,
            indent,
            "class:selected_bar" if is_btns else "class:unselected_title",
        )

        append_card_chrome(tokens, box_bot, inner_w, pad_l, indent)
        append_centered_notice(tokens, last_notice[0], inner_w)
        append_blank_frame_rows(tokens, pad_bottom, inner_w)
        return tokens

    field_map = {0: "site", 1: "username", 3: "password", 4: "notes"}
    kb = KeyBindings()

    @kb.add("up")
    @kb.add("s-tab")
    def _up(event):
        active_field[0] = (active_field[0] - 1) % 6

    @kb.add("down")
    @kb.add("tab")
    def _down(event):
        active_field[0] = (active_field[0] + 1) % 6

    @kb.add("left")
    def _left(event):
        if active_field[0] == 2:
            form_data["category_idx"] = (form_data["category_idx"] - 1) % len(CATEGORIES)
        elif active_field[0] == 5:
            action_btn_idx[0] = (action_btn_idx[0] - 1) % 3

    @kb.add("right")
    def _right(event):
        if active_field[0] == 2:
            form_data["category_idx"] = (form_data["category_idx"] + 1) % len(CATEGORIES)
        elif active_field[0] == 5:
            action_btn_idx[0] = (action_btn_idx[0] + 1) % 3

    @kb.add("<any>")
    def _type_char(event):
        key = field_map.get(active_field[0])
        if key:
            for ch in event.data:
                if ch not in ("\r", "\n", "\t"):
                    form_data[key] += ch

    @kb.add("backspace")
    def _backspace(event):
        key = field_map.get(active_field[0])
        if key and form_data[key]:
            form_data[key] = form_data[key][:-1]

    @kb.add("enter")
    def _enter(event):
        if active_field[0] < 5:
            active_field[0] += 1
            return

        if action_btn_idx[0] == 0:
            event.app.exit(
                result={
                    "site_name": form_data["site"].strip() or "NONE",
                    "username": form_data["username"].strip() or "NONE",
                    "category": CATEGORIES[form_data["category_idx"]],
                    "password": form_data["password"].strip() or "NONE",
                    "notes": form_data["notes"].strip() or "NONE",
                }
            )
        elif action_btn_idx[0] == 1:
            form_data["password"] = generate_password(length=16, symbols_set=STANDARD_SYMBOLS)
            last_notice[0] = gen_notice
        else:
            event.app.exit(result=None)

    @kb.add("c-g")
    def _quick_gen(event):
        form_data["password"] = generate_password(length=16, symbols_set=STANDARD_SYMBOLS)
        last_notice[0] = gen_notice

    @kb.add("escape")
    def _cancel_esc(event):
        event.app.exit(result=None)

    app = create_passbox_app(
        body_content=FormattedTextControl(get_form_formatted_text),
        custom_key_bindings=kb,
        full_screen=True,
        status_left=status_left,
        hotkey_text=" [Tab/Enter] Next Field  •  [←/→] Select  •  [Ctrl+G] Roll Key  •  [Esc] Cancel ",
    )
    return app.run()
