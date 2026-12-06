"""
Vault Viewer, Search & Manager Flow (`passbox.ui.vault_viewer_flow`).

Full-screen interactive Credential Explorer inside the PassBox framed container:
  - Interactive Search Query Filter
  - Scrollable / Selectable Credential List
  - In-frame Reveal, Copy, Edit, and Delete actions
"""

from typing import Dict, List

from prompt_toolkit.key_binding import KeyBindings
from prompt_toolkit.layout.controls import FormattedTextControl

from passbox import excel_storage
from passbox.clipboard import copy_to_clipboard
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
    truncate_cwidth,
)


def render_vault_viewer_screen() -> None:
    """Interactive full-screen Vault Credential Explorer."""
    search_query = [""]
    selected_idx = [0]
    is_searching = [False]
    revealed_map: Dict[int, bool] = {}
    last_flash = [""]

    def _get_filtered_creds() -> List[dict]:
        all_creds = excel_storage.get_all_credentials(mask_passwords=False)
        q = search_query[0].strip().lower()
        if not q:
            return all_creds
        return [
            c
            for c in all_creds
            if q in str(c.get("site_name", "")).lower()
            or q in str(c.get("username", "")).lower()
            or q in str(c.get("category", "")).lower()
            or q in str(c.get("notes", "")).lower()
        ]

    def get_viewer_formatted_text():
        term_width, term_height = get_terminal_dimensions()
        creds = _get_filtered_creds()
        if selected_idx[0] >= len(creds):
            selected_idx[0] = max(0, len(creds) - 1)

        header_rows = 10 if term_width >= 72 else 5
        table_capacity = max(4, term_height - header_rows - 10)
        start_idx = max(
            0, min(selected_idx[0] - (table_capacity // 2), max(0, len(creds) - table_capacity))
        )
        visible_creds = creds[start_idx : start_idx + table_capacity]

        content_rows = len(visible_creds) + 6
        inner_w, pad_top, pad_bottom = compute_body_padding(
            term_width, term_height, content_rows
        )
        card_w, pad_l, indent, box_inner_w = compute_card_geometry(
            inner_w, min_w=56, max_w=108, ratio=0.86
        )
        box_top, div_line, box_bot, _ = card_chrome_lines(
            "VAULT CREDENTIAL EXPLORER", box_inner_w
        )

        tokens = []
        append_blank_frame_rows(tokens, pad_top, inner_w)
        append_card_chrome(tokens, box_top, inner_w, pad_l, indent)

        q_disp = search_query[0]
        if is_searching[0]:
            search_title = f"  🔍 Search Query: [ {q_disp}_ ] (Press Enter when done)"
            search_right = ""
        else:
            search_title = f"  🔍 Search Filter: [ {q_disp or 'Type / to search'} ]"
            search_right = f"({len(creds)} accounts found)  "

        append_card_row(
            tokens,
            search_title,
            search_right,
            card_w,
            box_inner_w,
            inner_w,
            pad_l,
            indent,
            "class:selected_badge" if is_searching[0] else "class:unselected_badge",
        )
        append_card_chrome(tokens, div_line, inner_w, pad_l, indent)

        col_site = max(14, int(box_inner_w * 0.28))
        col_user = max(14, int(box_inner_w * 0.26))
        col_cat = max(10, int(box_inner_w * 0.18))
        col_pwd = max(8, box_inner_w - col_site - col_user - col_cat - 14)

        hdr_line = (
            "   "
            + "Service".ljust(col_site)
            + " │ "
            + "Username".ljust(col_user)
            + " │ "
            + "Category".ljust(col_cat)
            + " │ "
            + "Password".ljust(col_pwd)
        )
        append_card_row(
            tokens,
            hdr_line,
            "",
            card_w,
            box_inner_w,
            inner_w,
            pad_l,
            indent,
            "class:unselected_badge",
        )
        append_card_chrome(tokens, div_line, inner_w, pad_l, indent)

        if not creds:
            append_card_row(
                tokens,
                "  No credentials matched search",
                "",
                card_w,
                box_inner_w,
                inner_w,
                pad_l,
                indent,
                "class:unselected_title",
            )
        else:
            for rel_i, item in enumerate(visible_creds):
                abs_i = start_idx + rel_i
                is_sel = abs_i == selected_idx[0]
                cursor = " ▶ " if is_sel else "   "
                raw_p = str(item.get("password", "NONE"))
                pwd_show = raw_p if revealed_map.get(abs_i, False) else "••••••••"

                s_d = truncate_cwidth(str(item.get("site_name", "NONE")), col_site)
                u_d = truncate_cwidth(str(item.get("username", "NONE")), col_user)
                c_d = truncate_cwidth(str(item.get("category", "NONE")), col_cat)
                p_d = truncate_cwidth(pwd_show, col_pwd)

                row_str = (
                    cursor
                    + s_d.ljust(col_site)
                    + " │ "
                    + u_d.ljust(col_user)
                    + " │ "
                    + c_d.ljust(col_cat)
                    + " │ "
                    + p_d.ljust(col_pwd)
                )
                append_card_row(
                    tokens,
                    row_str,
                    "",
                    card_w,
                    box_inner_w,
                    inner_w,
                    pad_l,
                    indent,
                    "class:selected_bar" if is_sel else "class:unselected_title",
                )

        append_card_chrome(tokens, box_bot, inner_w, pad_l, indent)
        flash = last_flash[0]
        last_flash[0] = ""
        append_centered_notice(tokens, flash, inner_w)
        append_blank_frame_rows(tokens, pad_bottom, inner_w)
        return tokens

    kb = KeyBindings()

    @kb.add("up")
    def _up(event):
        if not is_searching[0]:
            selected_idx[0] = max(0, selected_idx[0] - 1)

    @kb.add("down")
    def _down(event):
        if not is_searching[0]:
            creds = _get_filtered_creds()
            selected_idx[0] = min(max(0, len(creds) - 1), selected_idx[0] + 1)

    @kb.add("/")
    def _start_search(event):
        is_searching[0] = True

    @kb.add("<any>")
    def _search_type(event):
        if is_searching[0]:
            for c in event.data:
                if c not in ("\r", "\n", "\t"):
                    search_query[0] += c
                    selected_idx[0] = 0

    @kb.add("backspace")
    def _search_backspace(event):
        if is_searching[0] and search_query[0]:
            search_query[0] = search_query[0][:-1]
            selected_idx[0] = 0

    @kb.add("enter")
    def _enter(event):
        if is_searching[0]:
            is_searching[0] = False
        else:
            creds = _get_filtered_creds()
            if creds and selected_idx[0] < len(creds):
                idx = selected_idx[0]
                revealed_map[idx] = not revealed_map.get(idx, False)

    @kb.add("e")
    def _edit_cred(event):
        if not is_searching[0]:
            creds = _get_filtered_creds()
            if creds and selected_idx[0] < len(creds):
                event.app.exit(result=("edit", creds[selected_idx[0]]))

    @kb.add("c")
    def _copy_pwd(event):
        if not is_searching[0]:
            creds = _get_filtered_creds()
            if creds and selected_idx[0] < len(creds):
                pwd = str(creds[selected_idx[0]].get("password", ""))
                _, msg = copy_to_clipboard(pwd)
                last_flash[0] = f"✓ {msg}"

    @kb.add("d")
    def _delete_cred(event):
        if not is_searching[0]:
            creds = _get_filtered_creds()
            if creds and selected_idx[0] < len(creds):
                item = creds[selected_idx[0]]
                site = str(item.get("site_name", "NONE"))
                user = str(item.get("username", "NONE"))
                excel_storage.delete_credential(site, user)
                last_flash[0] = f"✓ Deleted '{site}' ({user})"

    @kb.add("q")
    @kb.add("escape")
    def _exit(event):
        if is_searching[0]:
            is_searching[0] = False
        else:
            event.app.exit(result="quit")

    while True:
        app = create_passbox_app(
            body_content=FormattedTextControl(get_viewer_formatted_text),
            custom_key_bindings=kb,
            full_screen=True,
            status_left=" ● VAULT EXPLORER ",
            hotkey_text=" [/] Search  •  [Enter] Reveal  •  [E] Edit  •  [C] Copy  •  [D] Del  •  [q] Back ",
        )

        res = app.run()
        if isinstance(res, tuple) and res[0] == "edit":
            from passbox.ui.vault_edit_flow import render_edit_credential_screen

            if render_edit_credential_screen(res[1]):
                last_flash[0] = f"✓ Updated '{res[1].get('site_name', 'item')}'"
            continue
        break
