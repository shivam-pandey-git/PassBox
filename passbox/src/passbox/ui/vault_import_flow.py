"""
Vault Backup Import Studio (`passbox.ui.vault_import_flow`).

Interactive full-screen import studio inside the PassBox framed container:
  - File path input field
  - Conflict resolution strategy dial
  - Import summary & status
"""

from pathlib import Path

from prompt_toolkit.key_binding import KeyBindings
from prompt_toolkit.layout.controls import FormattedTextControl

from passbox import backup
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
    truncate_cwidth,
)

STRATEGIES = ["skip", "overwrite"]


def render_vault_import_screen() -> None:
    """Interactive form to import JSON/CSV backups inside the PassBox frame."""
    form_data = {"path": "", "strat_idx": 0}
    active_field = [0]  # 0: path, 1: strategy, 2: buttons
    btn_idx = [0]  # 0: Import, 1: Cancel
    last_notice = [""]

    def get_form_formatted_text():
        term_width, term_height = get_terminal_dimensions()
        inner_w, pad_top, pad_bottom = compute_body_padding(term_width, term_height, 10)
        card_w, pad_l, indent, box_inner_w = compute_card_geometry(inner_w)
        box_top, box_div, box_bot, _ = card_chrome_lines(
            "IMPORT / RESTORE VAULT BACKUP", box_inner_w
        )
        box_sub = "│" + make_box_row(
            "  Restore accounts from .json or .csv backup file", "", box_inner_w
        ) + "│"

        tokens = []
        append_blank_frame_rows(tokens, pad_top, inner_w)
        for line in (box_top, box_sub, box_div):
            append_card_chrome(tokens, line, inner_w, pad_l, indent)

        val_w = max(18, box_inner_w - 28)

        is_0 = active_field[0] == 0
        c0 = " ▶ " if is_0 else "   "
        p_disp = truncate_cwidth(form_data["path"], val_w, from_start=True)
        append_card_row(
            tokens,
            f"{c0}1. Backup File Path:",
            f"[{p_disp:<{val_w}}]",
            card_w,
            box_inner_w,
            inner_w,
            pad_l,
            indent,
            "class:selected_bar" if is_0 else "class:unselected_title",
        )

        is_1 = active_field[0] == 1
        c1 = " ▶ " if is_1 else "   "
        strat_name = "Skip Duplicates" if form_data["strat_idx"] == 0 else "Overwrite Existing"
        strat_disp = f"◄ [ {strat_name} ] ►" if is_1 else f"  [ {strat_name} ]  "
        append_card_row(
            tokens,
            f"{c1}2. Duplicate Rule  :",
            strat_disp,
            card_w,
            box_inner_w,
            inner_w,
            pad_l,
            indent,
            "class:selected_bar" if is_1 else "class:unselected_title",
        )

        append_card_chrome(tokens, box_div, inner_w, pad_l, indent)

        is_2 = active_field[0] == 2
        b0 = "● [ 📥 Start Import ]" if (is_2 and btn_idx[0] == 0) else "[ 📥 Start Import ]"
        b1 = "● [ ↩ Cancel ]" if (is_2 and btn_idx[0] == 1) else "[ ↩ Cancel ]"
        append_card_row(
            tokens,
            f"  {b0}     {b1}",
            "",
            card_w,
            box_inner_w,
            inner_w,
            pad_l,
            indent,
            "class:selected_bar" if is_2 else "class:unselected_title",
        )

        append_card_chrome(tokens, box_bot, inner_w, pad_l, indent)
        append_centered_notice(tokens, last_notice[0], inner_w)
        append_blank_frame_rows(tokens, pad_bottom, inner_w)
        return tokens

    kb = KeyBindings()

    @kb.add("up")
    @kb.add("s-tab")
    def _up(event):
        active_field[0] = (active_field[0] - 1) % 3

    @kb.add("down")
    @kb.add("tab")
    def _down(event):
        active_field[0] = (active_field[0] + 1) % 3

    @kb.add("left")
    def _left(event):
        if active_field[0] == 1:
            form_data["strat_idx"] = (form_data["strat_idx"] - 1) % len(STRATEGIES)
        elif active_field[0] == 2:
            btn_idx[0] = (btn_idx[0] - 1) % 2

    @kb.add("right")
    def _right(event):
        if active_field[0] == 1:
            form_data["strat_idx"] = (form_data["strat_idx"] + 1) % len(STRATEGIES)
        elif active_field[0] == 2:
            btn_idx[0] = (btn_idx[0] + 1) % 2

    @kb.add("<any>")
    def _type_char(event):
        if active_field[0] == 0:
            for c in event.data:
                if c not in ("\r", "\n", "\t"):
                    form_data["path"] += c

    @kb.add("backspace")
    def _backspace(event):
        if active_field[0] == 0 and form_data["path"]:
            form_data["path"] = form_data["path"][:-1]

    @kb.add("enter")
    def _enter(event):
        if active_field[0] < 2:
            active_field[0] += 1
            return

        if btn_idx[0] != 0:
            event.app.exit()
            return

        raw_p = form_data["path"].strip().strip('"\'')
        if not raw_p:
            last_notice[0] = "❌ Please enter a file path!"
            return

        p = Path(raw_p)
        if not p.exists():
            last_notice[0] = "❌ File does not exist!"
            return

        success, msg, records = backup.parse_backup_file(p)
        if not success or not records:
            last_notice[0] = f"❌ {msg}"
            return

        strategy = STRATEGIES[form_data["strat_idx"]]
        added, updated, skipped = backup.import_vault_records(
            records=records,
            duplicate_strategy=strategy,
        )

        show_notice_modal_screen(
            title="✓ VAULT RESTORE COMPLETED",
            message_lines=[
                f"File    : {p.name}",
                f"Added   : {added} new account(s)",
                f"Updated : {updated} account(s)",
                f"Skipped : {skipped} account(s)",
                "",
                "Press [Enter] to return...",
            ],
            status_left=" ● RESTORE FINISHED ",
        )
        event.app.exit()

    @kb.add("escape")
    def _cancel(event):
        event.app.exit()

    app = create_passbox_app(
        body_content=FormattedTextControl(get_form_formatted_text),
        custom_key_bindings=kb,
        full_screen=True,
        status_left=" ● VAULT IMPORT ",
        hotkey_text=" [Tab/Enter] Next Field  •  [←/→] Rule  •  [Esc] Cancel ",
    )
    app.run()
