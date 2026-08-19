"""
Vault Backup Import Studio (`passbox.ui.vault_import_flow`).

Interactive full-screen import studio inside the Yellow Classic ASCII Framed Container:
  - File path input field
  - Conflict resolution strategy dial
  - Import summary & status
"""

from pathlib import Path
import shutil
from typing import Optional, Dict, Any, List
from prompt_toolkit.application import Application
from prompt_toolkit.application.current import get_app
from prompt_toolkit.layout import Layout, HSplit, Window
from prompt_toolkit.layout.controls import FormattedTextControl
from prompt_toolkit.key_binding import KeyBindings
from prompt_toolkit.utils import get_cwidth

from passbox import backup, excel_storage
from passbox.ui.app import create_passbox_app, show_notice_modal_screen

STRATEGIES = ["skip", "overwrite"]


def render_vault_import_screen() -> None:
    """
    Interactive form to import JSON/CSV backups inside Yellow Classic ASCII frame.
    """
    form_data = {
        "path": "",
        "strat_idx": 0,
    }
    active_field = [0]  # 0: path, 1: strategy, 2: buttons
    btn_idx = [0]  # 0: Import, 1: Cancel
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
        content_rows = 10

        available_body_rows = max(content_rows, term_height - header_rows - footer_rows)
        extra_rows = max(0, available_body_rows - content_rows)
        pad_top = extra_rows // 2
        pad_bottom = extra_rows - pad_top

        for _ in range(pad_top):
            tokens.append(("class:border", "|"))
            tokens.append(("", " " * inner_w))
            tokens.append(("class:border", "|\n"))

        card_w = min(inner_w - 4, 60)
        pad_l = max(0, (inner_w - card_w) // 2)
        indent = " " * pad_l

        box_top = "┌── IMPORT / RESTORE VAULT BACKUP ───────────────────────┐"
        box_sub = "│ Restore accounts from .json or .csv backup file        │"
        box_div = "├────────────────────────────────────────────────────────┤"

        for b_line in [box_top, box_sub, box_div]:
            cw = get_cwidth(b_line)
            tokens.append(("class:border", "|"))
            tokens.append(("", indent + b_line + (" " * max(0, inner_w - pad_l - cw))))
            tokens.append(("class:border", "|\n"))

        # Field 0: Path
        is_0 = (active_field[0] == 0)
        c0 = " ▶ " if is_0 else "   "
        p_disp = form_data["path"]
        if len(p_disp) > 28:
            p_disp = "..." + p_disp[-25:]
        line0 = f"│{c0}1. Backup File Path: [{p_disp:<28}] │"
        cw0 = get_cwidth(line0)
        tokens.append(("class:border", "|"))
        tokens.append(("", indent))
        tokens.append(("class:selected_title" if is_0 else "class:unselected_title", line0))
        tokens.append(("", " " * max(0, inner_w - pad_l - cw0)))
        tokens.append(("class:border", "|\n"))

        # Field 1: Strategy
        is_1 = (active_field[0] == 1)
        c1 = " ▶ " if is_1 else "   "
        strat_name = "Skip Duplicates" if form_data["strat_idx"] == 0 else "Overwrite Existing"
        strat_disp = f"◄ [ {strat_name} ] ►" if is_1 else f"  [ {strat_name} ]  "
        line1 = f"│{c1}2. Duplicate Rule  : {strat_disp:<30} │"
        cw1 = get_cwidth(line1)
        tokens.append(("class:border", "|"))
        tokens.append(("", indent))
        tokens.append(("class:selected_title" if is_1 else "class:unselected_title", line1))
        tokens.append(("", " " * max(0, inner_w - pad_l - cw1)))
        tokens.append(("class:border", "|\n"))

        # Divider
        cw_div2 = get_cwidth(box_div)
        tokens.append(("class:border", "|"))
        tokens.append(("", indent + box_div + (" " * max(0, inner_w - pad_l - cw_div2))))
        tokens.append(("class:border", "|\n"))

        # Buttons
        is_2 = (active_field[0] == 2)
        b0 = "● [ 📥 Start Import ]" if (is_2 and btn_idx[0] == 0) else "[ 📥 Start Import ]"
        b1 = "● [ ↩ Cancel ]" if (is_2 and btn_idx[0] == 1) else "[ ↩ Cancel ]"
        btn_line = f"│           {b0}       {b1}          │"
        cw_btn = get_cwidth(btn_line)
        tokens.append(("class:border", "|"))
        tokens.append(("", indent))
        tokens.append(("class:selected_badge" if is_2 else "class:unselected_badge", btn_line))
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
                if c not in ["\r", "\n", "\t"]:
                    form_data["path"] += c

    @kb.add("backspace")
    def _backspace(event):
        if active_field[0] == 0:
            if form_data["path"]:
                form_data["path"] = form_data["path"][:-1]

    @kb.add("enter")
    def _enter(event):
        if active_field[0] < 2:
            active_field[0] += 1
        else:
            if btn_idx[0] == 0:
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
            else:
                event.app.exit()

    @kb.add("escape")
    def _cancel(event):
        event.app.exit()

    menu_control = FormattedTextControl(get_form_formatted_text)
    app = create_passbox_app(
        body_content=menu_control,
        custom_key_bindings=kb,
        full_screen=True,
        status_left=" ● VAULT IMPORT ",
        hotkey_text=" [Tab/Enter] Next Field  •  [←/→] Rule  •  [Esc] Cancel ",
    )

    app.run()
