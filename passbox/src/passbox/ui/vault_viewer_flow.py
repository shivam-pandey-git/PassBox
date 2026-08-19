"""
Vault Viewer, Search & Manager Flow (`passbox.ui.vault_viewer_flow`).

Full-screen interactive Credential Explorer inside the Yellow Classic ASCII Framed Container:
  - Interactive Search Query Filter
  - Scrollable / Selectable Credential List
  - In-frame Reveal, Copy, Edit, and Delete actions
"""

import shutil
from typing import Optional, Dict, Any, List
from prompt_toolkit.application import Application
from prompt_toolkit.application.current import get_app
from prompt_toolkit.layout import Layout, HSplit, Window
from prompt_toolkit.layout.controls import FormattedTextControl
from prompt_toolkit.key_binding import KeyBindings
from prompt_toolkit.utils import get_cwidth

from passbox import excel_storage
from passbox.clipboard import copy_to_clipboard
from passbox.ui.app import create_passbox_app, show_notice_modal_screen


def render_vault_viewer_screen() -> None:
    """
    Interactive full-screen Vault Credential Explorer.
    """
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
        res = []
        for c in all_creds:
            s = str(c.get("site_name", "")).lower()
            u = str(c.get("username", "")).lower()
            cat = str(c.get("category", "")).lower()
            n = str(c.get("notes", "")).lower()
            if q in s or q in u or q in cat or q in n:
                res.append(c)
        return res

    def get_viewer_formatted_text():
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
        
        creds = _get_filtered_creds()
        if selected_idx[0] >= len(creds):
            selected_idx[0] = max(0, len(creds) - 1)

        # Calculate visible table rows
        table_capacity = max(4, term_height - header_rows - footer_rows - 7)
        start_idx = max(0, min(selected_idx[0] - (table_capacity // 2), max(0, len(creds) - table_capacity)))
        visible_creds = creds[start_idx : start_idx + table_capacity]

        content_rows = len(visible_creds) + 6
        available_body_rows = max(content_rows, term_height - header_rows - footer_rows)
        extra_rows = max(0, available_body_rows - content_rows)
        pad_top = extra_rows // 2
        pad_bottom = extra_rows - pad_top

        for _ in range(pad_top):
            tokens.append(("class:border", "|"))
            tokens.append(("", " " * inner_w))
            tokens.append(("class:border", "|\n"))

        card_w = min(inner_w - 4, 74 if term_width >= 80 else 46)
        pad_l = max(0, (inner_w - card_w) // 2)
        indent = " " * pad_l

        # Search Bar Box
        q_disp = search_query[0]
        if is_searching[0]:
            search_title = f"Search Query: [ {q_disp}_ ] (Press Enter when done)"
        else:
            search_title = f"Search Filter: [ {q_disp or 'Type / to search'} ] ({len(creds)} found)"

        box_top = "┌── VAULT CREDENTIAL EXPLORER ────────────────────────────┐"
        cw_top = get_cwidth(box_top)
        tokens.append(("class:border", "|"))
        tokens.append(("", indent + box_top + (" " * max(0, inner_w - pad_l - cw_top))))
        tokens.append(("class:border", "|\n"))

        s_line = f"│ 🔍 {search_title:<54} │"
        cw_s = get_cwidth(s_line)
        tokens.append(("class:border", "|"))
        tokens.append(("", indent))
        tokens.append(("class:selected_badge" if is_searching[0] else "class:unselected_badge", s_line))
        tokens.append(("", " " * max(0, inner_w - pad_l - cw_s)))
        tokens.append(("class:border", "|\n"))

        div_line = "├─────────────────────────────────────────────────────────┤"
        cw_div = get_cwidth(div_line)
        tokens.append(("class:border", "|"))
        tokens.append(("", indent + div_line + (" " * max(0, inner_w - pad_l - cw_div))))
        tokens.append(("class:border", "|\n"))

        if not creds:
            empty_msg = "│                No credentials matched search            │"
            cw_e = get_cwidth(empty_msg)
            tokens.append(("class:border", "|"))
            tokens.append(("", indent + empty_msg + (" " * max(0, inner_w - pad_l - cw_e))))
            tokens.append(("class:border", "|\n"))
        else:
            for rel_i, item in enumerate(visible_creds):
                abs_i = start_idx + rel_i
                is_sel = (abs_i == selected_idx[0])
                cursor = " ▶ " if is_sel else "   "
                site = str(item.get("site_name", "NONE"))[:14]
                user = str(item.get("username", "NONE"))[:14]
                cat = str(item.get("category", "NONE"))[:12]
                raw_p = str(item.get("password", "NONE"))
                pwd_show = raw_p[:10] if revealed_map.get(abs_i, False) else "••••••••"

                row_str = f"│{cursor}{site:<14} │ {user:<14} │ {cat:<10} │ {pwd_show:<8}│"
                cw_row = get_cwidth(row_str)
                tokens.append(("class:border", "|"))
                tokens.append(("", indent))
                tokens.append(("class:selected_title" if is_sel else "class:unselected_title", row_str))
                tokens.append(("", " " * max(0, inner_w - pad_l - cw_row)))
                tokens.append(("class:border", "|\n"))

        box_bot = "└─────────────────────────────────────────────────────────┘"
        cw_bot = get_cwidth(box_bot)
        tokens.append(("class:border", "|"))
        tokens.append(("", indent + box_bot + (" " * max(0, inner_w - pad_l - cw_bot))))
        tokens.append(("class:border", "|\n"))

        tokens.append(("class:border", "|"))
        if last_flash[0]:
            f_cw = get_cwidth(last_flash[0])
            f_pad = max(0, (inner_w - f_cw) // 2)
            f_rem = max(0, inner_w - f_pad - f_cw)
            tokens.append(("", " " * f_pad))
            tokens.append(("class:selected_badge", last_flash[0]))
            tokens.append(("", " " * f_rem))
            last_flash[0] = ""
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
                if c not in ["\r", "\n", "\t"]:
                    search_query[0] += c
                    selected_idx[0] = 0

    @kb.add("backspace")
    def _search_backspace(event):
        if is_searching[0]:
            if search_query[0]:
                search_query[0] = search_query[0][:-1]
                selected_idx[0] = 0

    @kb.add("enter")
    def _enter(event):
        if is_searching[0]:
            is_searching[0] = False
        else:
            creds = _get_filtered_creds()
            if creds and selected_idx[0] < len(creds):
                # Toggle reveal
                idx = selected_idx[0]
                revealed_map[idx] = not revealed_map.get(idx, False)

    @kb.add("e")
    def _edit_cred(event):
        if not is_searching[0]:
            creds = _get_filtered_creds()
            if creds and selected_idx[0] < len(creds):
                item = creds[selected_idx[0]]
                event.app.exit(result=("edit", item))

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
        menu_control = FormattedTextControl(get_viewer_formatted_text)
        app = create_passbox_app(
            body_content=menu_control,
            custom_key_bindings=kb,
            full_screen=True,
            status_left=" ● VAULT EXPLORER ",
            hotkey_text=" [/] Search  •  [Enter] Reveal  •  [E] Edit  •  [C] Copy  •  [D] Del  •  [q] Back ",
        )

        res = app.run()
        if isinstance(res, tuple) and res[0] == "edit":
            from passbox.ui.vault_edit_flow import render_edit_credential_screen
            updated = render_edit_credential_screen(res[1])
            if updated:
                last_flash[0] = f"✓ Updated '{res[1].get('site_name', 'item')}'"
            continue
        break

