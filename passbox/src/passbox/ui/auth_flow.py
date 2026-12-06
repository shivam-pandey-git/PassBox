"""
Master Password Authentication Flow (`passbox.ui.auth_flow`).

Full-screen Master Password login & setup inside the PassBox framed container:
  - Setup screen for first-time users (Create & Confirm Master Key)
  - Login screen for returning users with attempt tracking & in-frame masked buffer
"""

from prompt_toolkit.key_binding import KeyBindings
from prompt_toolkit.layout.controls import FormattedTextControl

from passbox import auth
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
)


def render_auth_login_screen() -> bool:
    """Authenticate master password inside the PassBox framed container."""
    if not auth.is_master_password_set():
        return _render_first_time_setup_screen()
    return _render_returning_login_screen()


def _render_returning_login_screen() -> bool:
    typed_pwd = [""]
    attempts_left = [3]
    last_err = [""]

    def get_login_formatted_text():
        term_width, term_height = get_terminal_dimensions()
        inner_w, pad_top, pad_bottom = compute_body_padding(term_width, term_height, 8)
        card_w, pad_l, indent, box_inner_w = compute_card_geometry(inner_w, max_w=86, ratio=0.76)
        box_top, box_div, box_bot, _ = card_chrome_lines("MASTER PASSWORD AUTHENTICATION", box_inner_w)
        box_sub = "│" + make_box_row(
            f"  Enter Master Password ({attempts_left[0]} attempt(s) remaining)", "", box_inner_w
        ) + "│"

        tokens = []
        append_blank_frame_rows(tokens, pad_top, inner_w)
        for line in (box_top, box_sub, box_div):
            append_card_chrome(tokens, line, inner_w, pad_l, indent)

        val_w = max(18, box_inner_w - 18)
        masked_disp = "•" * len(typed_pwd[0])
        append_card_row(
            tokens,
            " ▶ 🔑 Master Key :",
            f"[{masked_disp:<{val_w}}]",
            card_w,
            box_inner_w,
            inner_w,
            pad_l,
            indent,
            "class:selected_bar",
        )

        append_card_chrome(tokens, box_bot, inner_w, pad_l, indent)
        append_centered_notice(tokens, last_err[0], inner_w)
        append_blank_frame_rows(tokens, pad_bottom, inner_w)
        return tokens

    kb = KeyBindings()

    @kb.add("<any>")
    def _type_char(event):
        for c in event.data:
            if c not in ("\r", "\n", "\t"):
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

    app = create_passbox_app(
        body_content=FormattedTextControl(get_login_formatted_text),
        custom_key_bindings=kb,
        full_screen=True,
        status_left=" ● VAULT LOCKED ",
        hotkey_text=" [Type] Key  •  [Enter] Unlock  •  [Esc] Exit ",
    )
    return bool(app.run())


def _render_first_time_setup_screen() -> bool:
    form_data = {"p1": "", "p2": ""}
    active_field = [0]
    last_err = [""]

    def get_setup_formatted_text():
        term_width, term_height = get_terminal_dimensions()
        inner_w, pad_top, pad_bottom = compute_body_padding(term_width, term_height, 10)
        card_w, pad_l, indent, box_inner_w = compute_card_geometry(inner_w, max_w=86, ratio=0.76)
        box_top, box_div, box_bot, _ = card_chrome_lines(
            "FIRST TIME SETUP: CREATE MASTER KEY", box_inner_w
        )
        box_sub = "│" + make_box_row(
            "  Choose a strong master password (min 8 chars)", "", box_inner_w
        ) + "│"

        tokens = []
        append_blank_frame_rows(tokens, pad_top, inner_w)
        for line in (box_top, box_sub, box_div):
            append_card_chrome(tokens, line, inner_w, pad_l, indent)

        val_w = max(18, box_inner_w - 28)
        for idx, key, label in (
            (0, "p1", "1. Master Password :"),
            (1, "p2", "2. Confirm Password:"),
        ):
            is_active = active_field[0] == idx
            cursor = " ▶ " if is_active else "   "
            masked = "•" * len(form_data[key])
            append_card_row(
                tokens,
                f"{cursor}{label}",
                f"[{masked:<{val_w}}]",
                card_w,
                box_inner_w,
                inner_w,
                pad_l,
                indent,
                "class:selected_bar" if is_active else "class:unselected_title",
            )

        append_card_chrome(tokens, box_bot, inner_w, pad_l, indent)
        append_centered_notice(tokens, last_err[0], inner_w)
        append_blank_frame_rows(tokens, pad_bottom, inner_w)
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
            if c not in ("\r", "\n", "\t"):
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
            return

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

    app = create_passbox_app(
        body_content=FormattedTextControl(get_setup_formatted_text),
        custom_key_bindings=kb,
        full_screen=True,
        status_left=" ● INITIAL SETUP ",
        hotkey_text=" [Tab/Enter] Next Field  •  [Enter] Confirm  •  [Esc] Exit ",
    )
    return bool(app.run())
