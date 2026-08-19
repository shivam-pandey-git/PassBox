"""
Master Password Change Studio (`passbox.ui.password_change_flow`).

Interactive in-frame form for changing Master Password.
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


def render_password_change_screen() -> None:
    """
    Interactive form to change master password inside Yellow Classic ASCII frame.
    """
    form_data = {
        "current": "",
        "new": "",
        "confirm": "",
    }
    active_field = [0]  # 0: current, 1: new, 2: confirm, 3: buttons
    btn_idx = [0]  # 0: Save, 1: Cancel
    last_notice = [""]

    def get_form_formatted_text():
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
        content_rows = 11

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

        box_top = "┌── CHANGE MASTER PASSWORD ──────────────────────────────┐"
        box_sub = "│ Enter current & new master keys (min 8 chars)          │"
        box_div = "├────────────────────────────────────────────────────────┤"

        for b_line in [box_top, box_sub, box_div]:
            cw = get_cwidth(b_line)
            tokens.append(("class:border", "|"))
            tokens.append(("", indent + b_line + (" " * max(0, inner_w - pad_l - cw))))
            tokens.append(("class:border", "|\n"))

        # Field 0: Current
        is_0 = (active_field[0] == 0)
        c0 = " ▶ " if is_0 else "   "
        disp0 = "•" * len(form_data["current"])
        line0 = f"│{c0}1. Current Password: [{disp0:<26}]       │"
        cw0 = get_cwidth(line0)
        tokens.append(("class:border", "|"))
        tokens.append(("", indent))
        tokens.append(("class:selected_title" if is_0 else "class:unselected_title", line0))
        tokens.append(("", " " * max(0, inner_w - pad_l - cw0)))
        tokens.append(("class:border", "|\n"))

        # Field 1: New
        is_1 = (active_field[0] == 1)
        c1 = " ▶ " if is_1 else "   "
        disp1 = "•" * len(form_data["new"])
        line1 = f"│{c1}2. New Password    : [{disp1:<26}]       │"
        cw1 = get_cwidth(line1)
        tokens.append(("class:border", "|"))
        tokens.append(("", indent))
        tokens.append(("class:selected_title" if is_1 else "class:unselected_title", line1))
        tokens.append(("", " " * max(0, inner_w - pad_l - cw1)))
        tokens.append(("class:border", "|\n"))

        # Field 2: Confirm
        is_2 = (active_field[0] == 2)
        c2 = " ▶ " if is_2 else "   "
        disp2 = "•" * len(form_data["confirm"])
        line2 = f"│{c2}3. Confirm New Key : [{disp2:<26}]       │"
        cw2 = get_cwidth(line2)
        tokens.append(("class:border", "|"))
        tokens.append(("", indent))
        tokens.append(("class:selected_title" if is_2 else "class:unselected_title", line2))
        tokens.append(("", " " * max(0, inner_w - pad_l - cw2)))
        tokens.append(("class:border", "|\n"))

        # Divider
        cw_div2 = get_cwidth(box_div)
        tokens.append(("class:border", "|"))
        tokens.append(("", indent + box_div + (" " * max(0, inner_w - pad_l - cw_div2))))
        tokens.append(("class:border", "|\n"))

        # Buttons
        is_3 = (active_field[0] == 3)
        b0 = "● [ 💾 Update Master Key ]" if (is_3 and btn_idx[0] == 0) else "[ 💾 Update Master Key ]"
        b1 = "● [ ↩ Cancel ]" if (is_3 and btn_idx[0] == 1) else "[ ↩ Cancel ]"
        btn_line = f"│         {b0}     {b1}        │"
        cw_btn = get_cwidth(btn_line)
        tokens.append(("class:border", "|"))
        tokens.append(("", indent))
        tokens.append(("class:selected_badge" if is_3 else "class:unselected_badge", btn_line))
        tokens.append(("", " " * max(0, inner_w - pad_l - cw_btn)))
        tokens.append(("class:border", "|\n"))

        box_bot = "└────────────────────────────────────────────────────────┘"
        cw_bot = get_cwidth(box_bot)
        tokens.append(("class:border", "|"))
        tokens.append(("", indent + box_bot + (" " * max(0, inner_w - pad_l - cw_bot))))
        tokens.append(("class:border", "|\n"))

        tokens.append(("class:border", "|"))
        if last_notice[0]:
            n_cw = get_cwidth(last_notice[0])
            n_pad = max(0, (inner_w - n_cw) // 2)
            n_rem = max(0, inner_w - n_pad - n_cw)
            tokens.append(("", " " * n_pad))
            tokens.append(("class:selected_badge", last_notice[0]))
            tokens.append(("", " " * n_rem))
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
    def _up(event):
        active_field[0] = (active_field[0] - 1) % 4

    @kb.add("down")
    @kb.add("tab")
    def _down(event):
        active_field[0] = (active_field[0] + 1) % 4

    @kb.add("left")
    def _left(event):
        if active_field[0] == 3:
            btn_idx[0] = (btn_idx[0] - 1) % 2

    @kb.add("right")
    def _right(event):
        if active_field[0] == 3:
            btn_idx[0] = (btn_idx[0] + 1) % 2

    @kb.add("<any>")
    def _type_char(event):
        field_idx = active_field[0]
        field_map = {0: "current", 1: "new", 2: "confirm"}
        if field_idx in field_map:
            k = field_map[field_idx]
            for c in event.data:
                if c not in ["\r", "\n", "\t"]:
                    form_data[k] += c

    @kb.add("backspace")
    def _backspace(event):
        field_idx = active_field[0]
        field_map = {0: "current", 1: "new", 2: "confirm"}
        if field_idx in field_map:
            k = field_map[field_idx]
            if form_data[k]:
                form_data[k] = form_data[k][:-1]

    @kb.add("enter")
    def _enter(event):
        if active_field[0] < 3:
            active_field[0] += 1
        else:
            if btn_idx[0] == 0:
                cur_p = form_data["current"]
                new_p = form_data["new"]
                conf_p = form_data["confirm"]

                if not auth.verify_master_password(cur_p):
                    last_notice[0] = "❌ Incorrect current master password!"
                    return

                if not new_p or len(new_p) < 8:
                    last_notice[0] = "❌ New password must be at least 8 characters!"
                    return

                if new_p != conf_p:
                    last_notice[0] = "❌ New passwords do not match!"
                    return

                event.app.exit(result={"current": cur_p, "new": new_p})
            else:
                event.app.exit(result=None)

    @kb.add("escape")
    def _cancel(event):
        event.app.exit(result=None)

    menu_control = FormattedTextControl(get_form_formatted_text)
    app = create_passbox_app(
        body_content=menu_control,
        custom_key_bindings=kb,
        full_screen=True,
        status_left=" ● MASTER PASSWORD ",
        hotkey_text=" [Tab/Enter] Next Field  •  [Enter] Confirm  •  [Esc] Cancel ",
    )

    res = app.run()
    if isinstance(res, dict):
        cur_p = res["current"]
        new_p = res["new"]
        success, msg = auth.change_master_password(cur_p, new_p)
        if success:
            show_notice_modal_screen(
                title="✓ MASTER PASSWORD CHANGED",
                message_lines=[
                    "Master key was re-encrypted and saved successfully.",
                    "",
                    "Press [Enter] to continue...",
                ],
                status_left=" ● SECURITY UPDATED ",
            )
        else:
            show_notice_modal_screen(
                title="❌ UPDATE FAILED",
                message_lines=[msg, "", "Press [Enter] to return..."],
                status_left=" ● ERROR ",
            )

