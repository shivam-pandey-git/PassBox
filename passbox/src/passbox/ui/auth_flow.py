"""
Master Password Authentication Flow (`passbox.ui.auth_flow`).

Full-screen Master Password login & setup inside the Yellow Classic ASCII Framed Container:
  - Setup screen for first-time users (Create & Confirm Master Key)
  - Login screen for returning users with attempt tracking & in-frame masked buffer
"""

import shutil
from typing import Optional, Dict, Any, List
from prompt_toolkit.application import Application
from prompt_toolkit.application.current import get_app
from prompt_toolkit.layout import Layout, HSplit, Window
from prompt_toolkit.layout.controls import FormattedTextControl
from prompt_toolkit.key_binding import KeyBindings
from prompt_toolkit.utils import get_cwidth

from passbox import auth
from passbox.ui.app import create_passbox_app, show_notice_modal_screen


def render_auth_login_screen() -> bool:
    """
    Authenticate master password inside the Yellow Classic ASCII Framed Container.
    """
    if not auth.is_master_password_set():
        # First-time Setup
        return _render_first_time_setup_screen()
    else:
        # Login
        return _render_returning_login_screen()


def _render_returning_login_screen() -> bool:
    typed_pwd = [""]
    attempts_left = [3]
    last_err = [""]

    def get_login_formatted_text():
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

        card_w = min(inner_w - 4, 56)
        pad_l = max(0, (inner_w - card_w) // 2)
        indent = " " * pad_l

        box_top = "┌── MASTER PASSWORD AUTHENTICATION ──────────────┐"
        box_sub = f"│ Enter Master Password ({attempts_left[0]} attempt(s) remaining)     │"
        box_div = "├────────────────────────────────────────────────┤"

        masked_disp = "•" * len(typed_pwd[0])
        box_inp = f"│ Key: [{masked_disp:<39}] │"
        box_bot = "└────────────────────────────────────────────────┘"

        for b_line in [box_top, box_sub, box_div, box_inp, box_bot]:
            cw = get_cwidth(b_line)
            tokens.append(("class:border", "|"))
            tokens.append(("", indent + b_line + (" " * max(0, inner_w - pad_l - cw))))
            tokens.append(("class:border", "|\n"))

        tokens.append(("class:border", "|"))
        if last_err[0]:
            e_cw = get_cwidth(last_err[0])
            e_pad = max(0, (inner_w - e_cw) // 2)
            e_rem = max(0, inner_w - e_pad - e_cw)
            tokens.append(("", " " * e_pad))
            tokens.append(("class:selected_badge", last_err[0]))
            tokens.append(("", " " * e_rem))
        else:
            tokens.append(("", " " * inner_w))
        tokens.append(("class:border", "|\n"))

        for _ in range(pad_bottom):
            tokens.append(("class:border", "|"))
            tokens.append(("", " " * inner_w))
            tokens.append(("class:border", "|\n"))

        return tokens

    kb = KeyBindings()

    @kb.add("<any>")
    def _type_char(event):
        for c in event.data:
            if c not in ["\r", "\n", "\t"]:
                typed_pwd[0] += c

    @kb.add("backspace")
    def _backspace(event):
        if typed_pwd[0]:
            typed_pwd[0] = typed_pwd[0][:-1]

    @kb.add("enter")
    def _enter(event):
        entered = typed_pwd[0]
        typed_pwd[0] = ""
        if auth.verify_master_password(entered):
            event.app.exit(result=True)
        else:
            attempts_left[0] -= 1
            if attempts_left[0] <= 0:
                event.app.exit(result=False)
            else:
                last_err[0] = f"❌ Incorrect password! ({attempts_left[0]} left)"

    @kb.add("escape")
    @kb.add("c-c")
    def _cancel(event):
        event.app.exit(result=False)

    menu_control = FormattedTextControl(get_login_formatted_text)
    app = create_passbox_app(
        body_content=menu_control,
        custom_key_bindings=kb,
        full_screen=True,
        status_left=" ● VAULT LOCKED ",
        hotkey_text=" [Type] Key  •  [Enter] Unlock  •  [Esc] Exit ",
    )

    res = app.run()
    return bool(res)


def _render_first_time_setup_screen() -> bool:
    form_data = {"p1": "", "p2": ""}
    active_field = [0]
    last_err = [""]

    def get_setup_formatted_text():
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
        content_rows = 10

        available_body_rows = max(content_rows, term_height - header_rows - footer_rows)
        extra_rows = max(0, available_body_rows - content_rows)
        pad_top = extra_rows // 2
        pad_bottom = extra_rows - pad_top

        for _ in range(pad_top):
            tokens.append(("class:border", "|"))
            tokens.append(("", " " * inner_w))
            tokens.append(("class:border", "|\n"))

        card_w = min(inner_w - 4, 58)
        pad_l = max(0, (inner_w - card_w) // 2)
        indent = " " * pad_l

        box_top = "┌── FIRST TIME SETUP: CREATE MASTER KEY ─────────────────┐"
        box_sub = "│ Choose a strong master password (min 8 chars)          │"
        box_div = "├────────────────────────────────────────────────────────┤"

        for b_line in [box_top, box_sub, box_div]:
            cw = get_cwidth(b_line)
            tokens.append(("class:border", "|"))
            tokens.append(("", indent + b_line + (" " * max(0, inner_w - pad_l - cw))))
            tokens.append(("class:border", "|\n"))

        # P1
        is_0 = (active_field[0] == 0)
        c0 = " ▶ " if is_0 else "   "
        d0 = "•" * len(form_data["p1"])
        line0 = f"│{c0}1. Master Password : [{d0:<26}]       │"
        cw0 = get_cwidth(line0)
        tokens.append(("class:border", "|"))
        tokens.append(("", indent))
        tokens.append(("class:selected_title" if is_0 else "class:unselected_title", line0))
        tokens.append(("", " " * max(0, inner_w - pad_l - cw0)))
        tokens.append(("class:border", "|\n"))

        # P2
        is_1 = (active_field[0] == 1)
        c1 = " ▶ " if is_1 else "   "
        d1 = "•" * len(form_data["p2"])
        line1 = f"│{c1}2. Confirm Password: [{d1:<26}]       │"
        cw1 = get_cwidth(line1)
        tokens.append(("class:border", "|"))
        tokens.append(("", indent))
        tokens.append(("class:selected_title" if is_1 else "class:unselected_title", line1))
        tokens.append(("", " " * max(0, inner_w - pad_l - cw1)))
        tokens.append(("class:border", "|\n"))

        box_bot = "└────────────────────────────────────────────────────────┘"
        cw_bot = get_cwidth(box_bot)
        tokens.append(("class:border", "|"))
        tokens.append(("", indent + box_bot + (" " * max(0, inner_w - pad_l - cw_bot))))
        tokens.append(("class:border", "|\n"))

        tokens.append(("class:border", "|"))
        if last_err[0]:
            e_cw = get_cwidth(last_err[0])
            e_pad = max(0, (inner_w - e_cw) // 2)
            e_rem = max(0, inner_w - e_pad - e_cw)
            tokens.append(("", " " * e_pad))
            tokens.append(("class:selected_badge", last_err[0]))
            tokens.append(("", " " * e_rem))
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
    @kb.add("s-tab")
    def _up(event):
        active_field[0] = (active_field[0] - 1) % 2

    @kb.add("down")
    @kb.add("tab")
    def _down(event):
        active_field[0] = (active_field[0] + 1) % 2

    @kb.add("<any>")
    def _type_char(event):
        f = "p1" if active_field[0] == 0 else "p2"
        for c in event.data:
            if c not in ["\r", "\n", "\t"]:
                form_data[f] += c

    @kb.add("backspace")
    def _backspace(event):
        f = "p1" if active_field[0] == 0 else "p2"
        if form_data[f]:
            form_data[f] = form_data[f][:-1]

    @kb.add("enter")
    def _enter(event):
        if active_field[0] == 0:
            active_field[0] = 1
        else:
            p1 = form_data["p1"]
            p2 = form_data["p2"]
            if not p1 or len(p1) < 8:
                last_err[0] = "❌ Master password must be at least 8 characters!"
                return
            if p1 != p2:
                last_err[0] = "❌ Passwords do not match!"
                return
            auth.set_master_password(p1)
            event.app.exit(result=True)

    @kb.add("escape")
    def _cancel(event):
        event.app.exit(result=False)

    menu_control = FormattedTextControl(get_setup_formatted_text)
    app = create_passbox_app(
        body_content=menu_control,
        custom_key_bindings=kb,
        full_screen=True,
        status_left=" ● INITIAL SETUP ",
        hotkey_text=" [Tab/Enter] Next Field  •  [Enter] Confirm  •  [Esc] Exit ",
    )

    res = app.run()
    return bool(res)
