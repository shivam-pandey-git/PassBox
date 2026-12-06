"""
Master Password Change Studio (`passbox.ui.password_change_flow`).

Interactive in-frame form for changing Master Password.
"""

from prompt_toolkit.key_binding import KeyBindings
from prompt_toolkit.layout.controls import FormattedTextControl

from passbox import auth
from passbox.ui.app import create_passbox_app, show_notice_modal_screen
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


def render_password_change_screen() -> None:
    """Interactive form to change master password inside the PassBox frame."""
    form_data = {"current": "", "new": "", "confirm": ""}
    active_field = [0]  # 0: current, 1: new, 2: confirm, 3: buttons
    btn_idx = [0]  # 0: Save, 1: Cancel
    last_notice = [""]

    def get_form_formatted_text():
        term_width, term_height = get_terminal_dimensions()
        inner_w, pad_top, pad_bottom = compute_body_padding(term_width, term_height, 11)
        card_w, pad_l, indent, box_inner_w = compute_card_geometry(inner_w)
        box_top, box_div, box_bot, _ = card_chrome_lines("CHANGE MASTER PASSWORD", box_inner_w)
        box_sub = "│" + make_box_row(
            "  Enter current & new master keys (min 8 chars)", "", box_inner_w
        ) + "│"

        tokens = []
        append_blank_frame_rows(tokens, pad_top, inner_w)
        for line in (box_top, box_sub, box_div):
            append_card_chrome(tokens, line, inner_w, pad_l, indent)

        val_w = max(18, box_inner_w - 28)
        for idx, key, label in (
            (0, "current", "1. Current Password:"),
            (1, "new", "2. New Password    :"),
            (2, "confirm", "3. Confirm New Key :"),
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

        append_card_chrome(tokens, box_div, inner_w, pad_l, indent)

        is_btns = active_field[0] == 3
        b0 = "● [ 💾 Update Master Key ]" if (is_btns and btn_idx[0] == 0) else "[ 💾 Update Master Key ]"
        b1 = "● [ ↩ Cancel ]" if (is_btns and btn_idx[0] == 1) else "[ ↩ Cancel ]"
        append_card_row(
            tokens,
            f"  {b0}     {b1}",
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

    field_map = {0: "current", 1: "new", 2: "confirm"}
    kb = KeyBindings()

    @kb.add("up")
    @kb.add("s-tab")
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
        key = field_map.get(active_field[0])
        if key:
            for c in event.data:
                if c not in ("\r", "\n", "\t"):
                    form_data[key] += c

    @kb.add("backspace")
    def _backspace(event):
        key = field_map.get(active_field[0])
        if key and form_data[key]:
            form_data[key] = form_data[key][:-1]

    @kb.add("enter")
    def _enter(event):
        if active_field[0] < 3:
            active_field[0] += 1
            return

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

    app = create_passbox_app(
        body_content=FormattedTextControl(get_form_formatted_text),
        custom_key_bindings=kb,
        full_screen=True,
        status_left=" ● MASTER PASSWORD ",
        hotkey_text=" [Tab/Enter] Next Field  •  [Enter] Confirm  •  [Esc] Cancel ",
    )

    res = app.run()
    if isinstance(res, dict):
        success, msg = auth.change_master_password(res["current"], res["new"])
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
