"""
Password Strength & Entropy Analyzer Flow (`passbox.ui.strength_flow`).

Features an interactive Strength Dashboard inside the PassBox framed container:
  1. Interactive Password Input Screen (Typed / Pasted live in full-screen frame)
  2. Strength Dashboard: Score (0-100), Visual Meter, Bit Entropy, Composition, and Actions
"""

from typing import Any, Optional

from prompt_toolkit.application.current import get_app
from prompt_toolkit.key_binding import KeyBindings
from prompt_toolkit.layout.controls import FormattedTextControl

from passbox.clipboard import copy_to_clipboard
from passbox.strength import evaluate_password_strength
from passbox.ui.app import create_passbox_app
from passbox.ui.components import (
    append_blank_frame_rows,
    append_card_chrome,
    append_card_row,
    append_centered_notice,
    card_chrome_lines,
    compute_body_padding,
    compute_card_geometry,
    get_terminal_dimensions,
    make_box_row,
    truncate_cwidth,
)

CHECKER_ACTIONS = [
    {"key": "again", "icon": "🔄", "title": "Test Another"},
    {"key": "copy", "icon": "📋", "title": "Copy Password"},
    {"key": "save", "icon": "💾", "title": "Save to Vault"},
    {"key": "back", "icon": "↩", "title": "Back to Main"},
]


def prompt_strength_password_screen(output: Optional[Any] = None) -> Optional[str]:
    """Prompt user to type or paste a password directly inside the PassBox frame."""
    user_text = [""]

    def get_input_formatted_text():
        term_width, term_height = get_terminal_dimensions(get_app)
        inner_w, pad_top, pad_bottom = compute_body_padding(term_width, term_height, 8)
        card_w, pad_l, indent, box_inner_w = compute_card_geometry(inner_w, max_w=86, ratio=0.76)
        box_top, box_div, box_bot, _ = card_chrome_lines(
            "PASSWORD STRENGTH EVALUATOR", box_inner_w
        )
        box_sub = "│" + make_box_row("  Type or paste password to evaluate:", "", box_inner_w) + "│"
        display_pwd = truncate_cwidth(user_text[0], box_inner_w - 8, from_start=True)
        box_input = "│" + make_box_row(f"  >  {display_pwd}", "", box_inner_w) + "│"

        tokens = []
        append_blank_frame_rows(tokens, pad_top, inner_w)
        for line in (box_top, box_sub, box_div, box_input, box_bot):
            append_card_chrome(tokens, line, inner_w, pad_l, indent)
        append_blank_frame_rows(tokens, pad_bottom, inner_w)
        return tokens

    kb = KeyBindings()

    @kb.add("<any>")
    def _any_key(event):
        for c in event.data:
            if c not in ("\r", "\n", "\t"):
                user_text[0] += c

    @kb.add("backspace")
    def _backspace(event):
        if user_text[0]:
            user_text[0] = user_text[0][:-1]

    @kb.add("enter")
    def _enter(event):
        entered = user_text[0].strip()
        event.app.exit(result=entered if entered else None)

    @kb.add("escape")
    @kb.add("c-c")
    def _cancel(event):
        event.app.exit(result=None)

    app = create_passbox_app(
        body_content=FormattedTextControl(get_input_formatted_text),
        custom_key_bindings=kb,
        full_screen=True,
        output=output,
        status_left=" ● ENTER PASSWORD ",
        hotkey_text=" [Type/Paste] Key  •  [Enter] Evaluate  •  [Esc] Cancel ",
    )
    return app.run()


def render_strength_dashboard_screen(pwd: str) -> Optional[str]:
    """Render the unified Password Strength Dashboard inside the PassBox frame."""
    strength_info = evaluate_password_strength(pwd)
    selected_idx = [0]
    last_flash_msg = [""]

    def get_dashboard_formatted_text():
        term_width, term_height = get_terminal_dimensions(get_app)
        inner_w, pad_top, pad_bottom = compute_body_padding(term_width, term_height, 15)
        card_w, pad_l, indent, box_inner_w = compute_card_geometry(
            inner_w, max_w=108, ratio=0.84
        )
        top_bar, div_bar, bot_bar, empty_row = card_chrome_lines(
            "PASSWORD STRENGTH EVALUATION", box_inner_w
        )

        score = strength_info.get("score", 0)
        rating = strength_info.get("rating", "STRONG")
        entropy = strength_info.get("entropy", 0.0)
        details = strength_info.get("details", {})

        l_len = details.get("length", len(pwd))
        l_low = details.get("lowercase", sum(1 for c in pwd if c.islower()))
        l_upp = details.get("uppercase", sum(1 for c in pwd if c.isupper()))
        l_num = details.get("numbers", sum(1 for c in pwd if c.isdigit()))
        l_sym = details.get("symbols", max(0, l_len - l_low - l_upp - l_num))
        m_low = "✓" if l_low > 0 else "✗"
        m_upp = "✓" if l_upp > 0 else "✗"
        m_num = "✓" if l_num > 0 else "✗"
        m_sym = "✓" if l_sym > 0 else "✗"

        tokens = []
        append_blank_frame_rows(tokens, pad_top, inner_w)
        append_card_chrome(tokens, top_bar, inner_w, pad_l, indent)
        append_card_chrome(tokens, empty_row, inner_w, pad_l, indent)

        pwd_disp = truncate_cwidth(pwd, box_inner_w - 6)
        from prompt_toolkit.utils import get_cwidth

        pwd_cw = get_cwidth(pwd_disp)
        p_pad = max(0, (box_inner_w - pwd_cw) // 2)
        p_rem = max(0, box_inner_w - p_pad - pwd_cw)
        pad_r = max(0, inner_w - pad_l - card_w)
        tokens.append(("class:border", "|"))
        tokens.append(("", indent + "│" + (" " * p_pad)))
        tokens.append(("class:header", pwd_disp))
        tokens.append(("", (" " * p_rem) + "│" + (" " * pad_r)))
        tokens.append(("class:border", "|\n"))

        append_card_chrome(tokens, empty_row, inner_w, pad_l, indent)
        append_card_chrome(tokens, div_bar, inner_w, pad_l, indent)

        meter_len = max(6, min(20, box_inner_w - 58))
        filled = int((score / 100) * meter_len)
        meter = "█" * filled + "░" * (meter_len - filled)
        if box_inner_w >= 70:
            meta_left = f"  Rating: {rating} · Score: [{meter}] {score}/100"
            meta_right = f"Entropy: ~{entropy:.1f} Bits  "
        else:
            meta_left = f"  Score: [{meter}] {score}/100"
            meta_right = f"~{entropy:.0f}b  "
        append_card_row(
            tokens, meta_left, meta_right, card_w, box_inner_w, inner_w, pad_l, indent, ""
        )

        if box_inner_w >= 88:
            comp_left = f"  Composition: [{m_low} a-z Lower: {l_low}]  [{m_upp} A-Z Upper: {l_upp}]"
            comp_right = f"[{m_num} 0-9 Digits: {l_num}]  [{m_sym} Symbols: {l_sym}]  "
        elif box_inner_w >= 74:
            comp_left = f"  Composition: [{m_low} Lower: {l_low}] [{m_upp} Upper: {l_upp}]"
            comp_right = f"[{m_num} Digits: {l_num}] [{m_sym} Symbols: {l_sym}]  "
        elif box_inner_w >= 62:
            comp_left = f"  Composition: [{m_low} a-z: {l_low}] [{m_upp} A-Z: {l_upp}]"
            comp_right = f"[{m_num} 0-9: {l_num}] [{m_sym} Sym: {l_sym}]  "
        else:
            comp_left = f"  Composition: [{m_low} Low] [{m_upp} Upp] [{m_num} Num] [{m_sym} Sym]"
            comp_right = f"Len: {l_len}c  "
        append_card_row(
            tokens, comp_left, comp_right, card_w, box_inner_w, inner_w, pad_l, indent, ""
        )

        append_card_chrome(tokens, div_bar, inner_w, pad_l, indent)

        for idx, act in enumerate(CHECKER_ACTIONS):
            is_sel = idx == selected_idx[0]
            cursor = " ▶ " if is_sel else "   "
            badge_str = f"[{act['badge']}]" if act.get("badge") else ""
            append_card_row(
                tokens,
                f"{cursor}{idx + 1}. {act['icon']} {act['title']}",
                badge_str,
                card_w,
                box_inner_w,
                inner_w,
                pad_l,
                indent,
                "class:selected_bar" if is_sel else "class:unselected_title",
            )

        append_card_chrome(tokens, bot_bar, inner_w, pad_l, indent)
        if last_flash_msg[0]:
            flash = last_flash_msg[0]
            last_flash_msg[0] = ""
            append_centered_notice(tokens, flash, inner_w)
        append_blank_frame_rows(tokens, pad_bottom, inner_w)
        return tokens

    kb = KeyBindings()

    @kb.add("up")
    @kb.add("k")
    def _up(event):
        selected_idx[0] = (selected_idx[0] - 1) % len(CHECKER_ACTIONS)

    @kb.add("down")
    @kb.add("j")
    def _down(event):
        selected_idx[0] = (selected_idx[0] + 1) % len(CHECKER_ACTIONS)

    @kb.add("c")
    def _quick_copy(event):
        _, msg = copy_to_clipboard(pwd)
        last_flash_msg[0] = f"✓ {msg}"

    @kb.add("s")
    def _quick_save(event):
        event.app.exit(result="save")

    @kb.add("enter")
    def _enter(event):
        act = CHECKER_ACTIONS[selected_idx[0]]["key"]
        if act == "copy":
            _, msg = copy_to_clipboard(pwd)
            last_flash_msg[0] = f"✓ {msg}"
        else:
            event.app.exit(result=act)

    @kb.add("q")
    @kb.add("c-c")
    @kb.add("escape")
    def _quit(event):
        event.app.exit(result="back")

    for i in range(len(CHECKER_ACTIONS)):
        def _make_jump(num=i):
            def _jump(event):
                act = CHECKER_ACTIONS[num]["key"]
                if act == "copy":
                    _, msg = copy_to_clipboard(pwd)
                    last_flash_msg[0] = f"✓ {msg}"
                else:
                    event.app.exit(result=act)
            return _jump
        kb.add(str(i + 1))(_make_jump(i))

    app = create_passbox_app(
        body_content=FormattedTextControl(get_dashboard_formatted_text),
        custom_key_bindings=kb,
        full_screen=True,
        status_left=" ● STRENGTH ANALYZER ",
        hotkey_text=" [↑/↓] Action  •  [Enter] Select  •  [C] Copy  •  [S] Save  •  [q] Back ",
    )

    action = app.run()
    if action is None or action == "back":
        return "back"
    return action
