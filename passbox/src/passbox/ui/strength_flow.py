"""
Password Strength & Entropy Analyzer Flow (`passbox.ui.strength_flow`).

Features a 3-Column Studio Dashboard inside the Yellow Classic ASCII Framed Container:
  1. Interactive Password Input Screen (Typed / Pasted live in full-screen frame)
  2. 3-Column Strength Dashboard:
     - Left Column: Character Breakdown & Entropy Evaluation Table
     - Center Column: Glowing Password Output, Score (0-100), and Visual Meter
     - Right Column: Contextual Actions (Test Another, Copy, Save to Vault, Back)
"""

import shutil
from typing import Optional, Dict, Any, List
from prompt_toolkit.application import Application
from prompt_toolkit.application.current import get_app
from prompt_toolkit.layout import Layout, HSplit, Window
from prompt_toolkit.layout.controls import FormattedTextControl
from prompt_toolkit.key_binding import KeyBindings
from prompt_toolkit.utils import get_cwidth

from passbox.strength import evaluate_password_strength
from passbox.clipboard import copy_to_clipboard
from passbox.ui.app import create_passbox_app

CHECKER_ACTIONS = [
    {"key": "again", "icon": "🔄", "title": "Test Another"},
    {"key": "copy", "icon": "📋", "title": "Copy Password"},
    {"key": "save", "icon": "💾", "title": "Save to Vault"},
    {"key": "back", "icon": "↩", "title": "Back to Main"},
]


def prompt_strength_password_screen(output: Optional[Any] = None) -> Optional[str]:
    """
    Prompt user to type or paste a password directly inside the Yellow Classic ASCII frame.
    """
    user_text = [""]

    def get_input_formatted_text():
        try:
            term_width = get_app().output.get_size().columns
            term_height = get_app().output.get_size().rows
        except Exception:
            size = shutil.get_terminal_size(fallback=(80, 24))
            term_width, term_height = size.columns, size.lines

        inner_w = max(10, term_width - 2)
        tokens = []

        header_rows = 10 if term_width >= 72 else 5
        footer_rows = 3
        content_rows = 8

        available_body_rows = max(content_rows, term_height - header_rows - footer_rows)
        extra_rows = max(0, available_body_rows - content_rows)
        pad_top = extra_rows // 2
        pad_bottom = extra_rows - pad_top

        for _ in range(pad_top):
            tokens.append(("class:border", "|"))
            tokens.append(("", " " * inner_w))
            tokens.append(("class:border", "|\n"))

        card_w = min(inner_w - 4, 54)
        pad_l = max(0, (inner_w - card_w) // 2)
        indent = " " * pad_l

        box_top = "┌── PASSWORD STRENGTH EVALUATOR ───────────────────┐"
        box_sub = "│ Type or paste password to evaluate:              │"
        box_div = "├──────────────────────────────────────────────────┤"
        
        display_pwd = user_text[0]
        if len(display_pwd) > 36:
            display_pwd = "..." + display_pwd[-33:]
        box_input = f"│ > {display_pwd:<46} │"
        box_bot = "└──────────────────────────────────────────────────┘"

        for b_line in [box_top, box_sub, box_div, box_input, box_bot]:
            cw = get_cwidth(b_line)
            pad_r = max(0, inner_w - pad_l - cw)
            tokens.append(("class:border", "|"))
            tokens.append(("", indent + b_line + (" " * pad_r)))
            tokens.append(("class:border", "|\n"))

        for _ in range(pad_bottom):
            tokens.append(("class:border", "|"))
            tokens.append(("", " " * inner_w))
            tokens.append(("class:border", "|\n"))

        return tokens

    kb = KeyBindings()

    @kb.add("<any>")
    def _any_key(event):
        for c in event.data:
            if c not in ["\r", "\n", "\t"]:
                user_text[0] += c

    @kb.add("backspace")
    def _backspace(event):
        if user_text[0]:
            user_text[0] = user_text[0][:-1]

    @kb.add("enter")
    def _enter(event):
        if user_text[0].strip():
            event.app.exit(result=user_text[0].strip())
        else:
            event.app.exit(result=None)

    @kb.add("escape")
    @kb.add("c-c")
    def _cancel(event):
        event.app.exit(result=None)

    menu_control = FormattedTextControl(get_input_formatted_text)
    app = create_passbox_app(
        body_content=menu_control,
        custom_key_bindings=kb,
        full_screen=True,
        output=output,
        status_left=" ● ENTER PASSWORD ",
        hotkey_text=" [Type/Paste] Key  •  [Enter] Evaluate  •  [Esc] Cancel ",
    )

    return app.run()


def render_strength_dashboard_screen(pwd: str) -> Optional[str]:
    """
    Render the 3-Column Password Strength Dashboard in Yellow Classic ASCII frame.
    """
    strength_info = evaluate_password_strength(pwd)
    selected_idx = [0]
    last_flash_msg = [""]

    def get_dashboard_formatted_text():
        try:
            term_width = get_app().output.get_size().columns
            term_height = get_app().output.get_size().rows
        except Exception:
            size = shutil.get_terminal_size(fallback=(80, 24))
            term_width, term_height = size.columns, size.lines

        inner_w = max(10, term_width - 2)
        tokens = []

        header_rows = 10 if term_width >= 72 else 5
        footer_rows = 3
        content_rows = 12

        available_body_rows = max(content_rows, term_height - header_rows - footer_rows)
        extra_rows = max(0, available_body_rows - content_rows)
        pad_top = extra_rows // 2
        pad_bottom = extra_rows - pad_top

        for _ in range(pad_top):
            tokens.append(("class:border", "|"))
            tokens.append(("", " " * inner_w))
            tokens.append(("class:border", "|\n"))

        score = strength_info.get("score", 0)
        rating = strength_info.get("rating", "STRONG")
        entropy = strength_info.get("entropy", 0.0)
        details = strength_info.get("details", {})

        l_len = details.get("length", len(pwd))
        l_low = details.get("lowercase", 0)
        l_upp = details.get("uppercase", 0)
        l_num = details.get("numbers", 0)
        l_sym = details.get("symbols", 0)

        bar_len = 10
        filled = int((score / 100) * bar_len)
        meter = "█" * filled + "░" * (bar_len - filled)

        if term_width >= 78:
            col1_w = 22
            col2_w = 30
            col3_w = 22
            gap = 2
            total_content_w = col1_w + gap + col2_w + gap + col3_w
            pad_left = max(0, (inner_w - total_content_w) // 2)

            lines_c1 = [
                ("┌── METRICS ─────────┐", "class:unselected_badge"),
                (f"│ Length    : {l_len:>6} │", "class:unselected_title"),
                (f"│ Lowercase : {l_low:>6} │", "class:unselected_title"),
                (f"│ Uppercase : {l_upp:>6} │", "class:unselected_title"),
                (f"│ Digits    : {l_num:>6} │", "class:unselected_title"),
                (f"│ Symbols   : {l_sym:>6} │", "class:unselected_title"),
                (f"│ Entropy   :{entropy:>5.1f} b │", "class:selected_badge"),
                ("└────────────────────┘", "class:unselected_badge"),
            ]

            pwd_show = pwd if len(pwd) <= 24 else pwd[:21] + "..."
            lines_c2 = [
                ("┌── EVALUATED PASSWORD ──────┐", "class:unselected_badge"),
                (f"│ {pwd_show:^26} │", "class:header"),
                ("├────────────────────────────┤", "class:unselected_badge"),
                (f"│ Score: {score:>3}/100 [{meter}] │", "class:selected_badge"),
                (f"│ Rating: {rating:^18} │", "class:selected_title"),
                ("└────────────────────────────┘", "class:unselected_badge"),
                ("", ""),
                ("", ""),
            ]

            lines_c3 = [
                ("┌── ACTIONS ─────────┐", "class:unselected_badge"),
            ]
            for idx, act in enumerate(CHECKER_ACTIONS):
                is_sel = (idx == selected_idx[0])
                c_icon = act["icon"]
                c_title = act["title"]
                if is_sel:
                    lines_c3.append((f"│ ▶ {c_icon} {c_title:<12}│", "class:selected_title"))
                else:
                    lines_c3.append((f"│   {c_icon} {c_title:<12}│", "class:unselected_title"))
            lines_c3.append(("└────────────────────┘", "class:unselected_badge"))
            while len(lines_c3) < 8:
                lines_c3.append(("", ""))

            for r in range(8):
                t1, s1 = lines_c1[r] if r < len(lines_c1) else ("", "")
                t2, s2 = lines_c2[r] if r < len(lines_c2) else ("", "")
                t3, s3 = lines_c3[r] if r < len(lines_c3) else ("", "")

                t1_pad = t1 + (" " * max(0, col1_w - get_cwidth(t1)))
                t2_pad = t2 + (" " * max(0, col2_w - get_cwidth(t2)))
                t3_pad = t3 + (" " * max(0, col3_w - get_cwidth(t3)))

                row_visual = (" " * pad_left) + t1_pad + (" " * gap) + t2_pad + (" " * gap) + t3_pad
                row_cw = get_cwidth(row_visual)
                pad_r = max(0, inner_w - row_cw)

                tokens.append(("class:border", "|"))
                tokens.append(("", " " * pad_left))
                tokens.append((s1 or "", t1_pad))
                tokens.append(("", " " * gap))
                tokens.append((s2 or "", t2_pad))
                tokens.append(("", " " * gap))
                tokens.append((s3 or "", t3_pad))
                tokens.append(("", " " * pad_r))
                tokens.append(("class:border", "|\n"))

        else:
            box_width = min(inner_w - 4, 38)
            pad_left = max(0, (inner_w - box_width) // 2)
            indent = " " * pad_left

            pwd_show = pwd if len(pwd) <= 30 else pwd[:27] + "..."
            tokens.append(("class:border", "|"))
            tokens.append(("", indent + "┌── EVALUATED PASSWORD ─────────────┐\n"))
            tokens.append(("class:border", "|"))
            tokens.append(("", indent + f"│ {pwd_show:^33} │\n"))
            tokens.append(("class:border", "|"))
            tokens.append(("", indent + f"│ Score: {score:>3}/100 [{meter}] │\n"))
            tokens.append(("class:border", "|"))
            tokens.append(("", indent + "└───────────────────────────────────┘\n"))

            for idx, act in enumerate(CHECKER_ACTIONS):
                is_sel = (idx == selected_idx[0])
                cursor = " ▶ " if is_sel else "   "
                act_str = f"{cursor}{act['icon']} {act['title']:<24}"
                act_cw = get_cwidth(act_str)
                act_r = max(0, inner_w - pad_left - act_cw)

                tokens.append(("class:border", "|"))
                tokens.append(("", indent))
                tokens.append(("class:selected_title" if is_sel else "class:unselected_title", act_str))
                tokens.append(("", " " * act_r))
                tokens.append(("class:border", "|\n"))

        tokens.append(("class:border", "|"))
        if last_flash_msg[0]:
            flash_cw = get_cwidth(last_flash_msg[0])
            flash_pad = max(0, (inner_w - flash_cw) // 2)
            flash_rem = max(0, inner_w - flash_pad - flash_cw)
            tokens.append(("", (" " * flash_pad)))
            tokens.append(("class:selected_badge", f"{last_flash_msg[0]}"))
            tokens.append(("", (" " * flash_rem)))
            last_flash_msg[0] = ""
        else:
            tokens.append(("", " " * inner_w))
        tokens.append(("class:border", "|\n"))

        for _ in range(pad_bottom):
            tokens.append(("class:border", "|"))
            tokens.append(("", " " * inner_w))
            tokens.append(("class:border", "|\n"))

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

    menu_control = FormattedTextControl(get_dashboard_formatted_text)
    app = create_passbox_app(
        body_content=menu_control,
        custom_key_bindings=kb,
        full_screen=True,
        status_left=" ● STRENGTH ANALYZER ",
        hotkey_text=" [↑/↓] Action  •  [Enter] Select  •  [C] Copy  •  [S] Save  •  [q] Back ",
    )

    action = app.run()
    if action is None or action == "back":
        return "back"
    return action
