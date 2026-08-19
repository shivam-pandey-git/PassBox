"""
Interactive Credential Edit Studio (`passbox.ui.vault_edit_flow`).

Full-screen interactive Editor Form inside the Yellow Classic ASCII Framed Container:
  - Pre-fills existing credential data (Service, Username, Category, Password, Notes)
  - In-form password generation (`Ctrl+G` / Roll Key)
  - Category selector dial
  - Updates excel_storage record with in-frame validation
"""

import shutil
from typing import Optional, Dict, Any, List
from prompt_toolkit.application import Application
from prompt_toolkit.application.current import get_app
from prompt_toolkit.layout import Layout, HSplit, Window
from prompt_toolkit.layout.controls import FormattedTextControl
from prompt_toolkit.key_binding import KeyBindings
from prompt_toolkit.utils import get_cwidth

from passbox.generator import generate_password, STANDARD_SYMBOLS
from passbox import excel_storage
from passbox.ui.app import create_passbox_app, show_notice_modal_screen
from passbox.ui.vault_add_flow import CATEGORIES


def render_edit_credential_screen(item: Dict[str, Any]) -> bool:
    """
    Render the Edit Credential Form inside the Yellow Classic ASCII frame.
    Returns True if credential was updated, False if cancelled.
    """
    old_site = str(item.get("site_name", "NONE"))
    old_user = str(item.get("username", "NONE"))
    old_pass = excel_storage.get_unmasked_password(old_site, old_user) or str(item.get("raw_password", item.get("password", "NONE")))
    old_cat = str(item.get("category", "NONE"))
    old_notes = str(item.get("notes", "NONE"))

    cat_idx = 0
    if old_cat in CATEGORIES:
        cat_idx = CATEGORIES.index(old_cat)

    form_data = {
        "site": old_site if old_site != "NONE" else "",
        "username": old_user if old_user != "NONE" else "",
        "category_idx": cat_idx,
        "password": old_pass if old_pass != "NONE" else "",
        "notes": old_notes if old_notes != "NONE" else "",
    }

    active_field = [0]  # 0: site, 1: username, 2: category, 3: password, 4: notes, 5: buttons
    action_btn_idx = [0]  # 0: Save Changes, 1: Roll Key, 2: Cancel
    last_notice = [""]

    def get_edit_formatted_text():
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
        content_rows = 15

        available_body_rows = max(content_rows, term_height - header_rows - footer_rows)
        extra_rows = max(0, available_body_rows - content_rows)
        pad_top = extra_rows // 2
        pad_bottom = extra_rows - pad_top

        for _ in range(pad_top):
            tokens.append(("class:border", "|"))
            tokens.append(("", " " * inner_w))
            tokens.append(("class:border", "|\n"))

        card_w = min(inner_w - 4, 62)
        pad_l = max(0, (inner_w - card_w) // 2)
        indent = " " * pad_l

        box_top = "┌── EDIT CREDENTIAL STUDIO ──────────────────────────────┐"
        box_sub = f"│ Modifying: {old_site:<20} ({old_user:<18}) │"
        box_div = "├────────────────────────────────────────────────────────┤"

        for b_line in [box_top, box_sub, box_div]:
            cw = get_cwidth(b_line)
            tokens.append(("class:border", "|"))
            tokens.append(("", indent + b_line + (" " * max(0, inner_w - pad_l - cw))))
            tokens.append(("class:border", "|\n"))

        # Field 0: Service Name
        is_0 = (active_field[0] == 0)
        c0 = " ▶ " if is_0 else "   "
        s_disp = form_data["site"] if len(form_data["site"]) <= 30 else "..." + form_data["site"][-27:]
        line0 = f"│{c0}1. 🌐 Service Name: [{s_disp:<30}] │"
        cw0 = get_cwidth(line0)
        tokens.append(("class:border", "|"))
        tokens.append(("", indent))
        tokens.append(("class:selected_title" if is_0 else "class:unselected_title", line0))
        tokens.append(("", " " * max(0, inner_w - pad_l - cw0)))
        tokens.append(("class:border", "|\n"))

        # Field 1: Username / Email
        is_1 = (active_field[0] == 1)
        c1 = " ▶ " if is_1 else "   "
        u_disp = form_data["username"] if len(form_data["username"]) <= 30 else "..." + form_data["username"][-27:]
        line1 = f"│{c1}2. 👤 Username/Email: [{u_disp:<28}] │"
        cw1 = get_cwidth(line1)
        tokens.append(("class:border", "|"))
        tokens.append(("", indent))
        tokens.append(("class:selected_title" if is_1 else "class:unselected_title", line1))
        tokens.append(("", " " * max(0, inner_w - pad_l - cw1)))
        tokens.append(("class:border", "|\n"))

        # Field 2: Category dial
        is_2 = (active_field[0] == 2)
        c2 = " ▶ " if is_2 else "   "
        cat_str = CATEGORIES[form_data["category_idx"]]
        cat_disp = f"◄ [ {cat_str} ] ►" if is_2 else f"  [ {cat_str} ]  "
        line2 = f"│{c2}3. 📁 Category    : {cat_disp:<34}│"
        cw2 = get_cwidth(line2)
        tokens.append(("class:border", "|"))
        tokens.append(("", indent))
        tokens.append(("class:selected_title" if is_2 else "class:unselected_title", line2))
        tokens.append(("", " " * max(0, inner_w - pad_l - cw2)))
        tokens.append(("class:border", "|\n"))

        # Field 3: Password
        is_3 = (active_field[0] == 3)
        c3 = " ▶ " if is_3 else "   "
        p_disp = form_data["password"] if len(form_data["password"]) <= 30 else "..." + form_data["password"][-27:]
        line3 = f"│{c3}4. 🔑 Password    : [{p_disp:<30}] │"
        cw3 = get_cwidth(line3)
        tokens.append(("class:border", "|"))
        tokens.append(("", indent))
        tokens.append(("class:selected_title" if is_3 else "class:unselected_title", line3))
        tokens.append(("", " " * max(0, inner_w - pad_l - cw3)))
        tokens.append(("class:border", "|\n"))

        # Field 4: Notes
        is_4 = (active_field[0] == 4)
        c4 = " ▶ " if is_4 else "   "
        n_disp = form_data["notes"] if len(form_data["notes"]) <= 30 else "..." + form_data["notes"][-27:]
        line4 = f"│{c4}5. 📝 Notes / Info: [{n_disp:<30}] │"
        cw4 = get_cwidth(line4)
        tokens.append(("class:border", "|"))
        tokens.append(("", indent))
        tokens.append(("class:selected_title" if is_4 else "class:unselected_title", line4))
        tokens.append(("", " " * max(0, inner_w - pad_l - cw4)))
        tokens.append(("class:border", "|\n"))

        # Divider
        cw_div2 = get_cwidth(box_div)
        tokens.append(("class:border", "|"))
        tokens.append(("", indent + box_div + (" " * max(0, inner_w - pad_l - cw_div2))))
        tokens.append(("class:border", "|\n"))

        # Buttons
        is_5 = (active_field[0] == 5)
        b0 = "● [ 💾 Save Changes ]" if (is_5 and action_btn_idx[0] == 0) else "[ 💾 Save Changes ]"
        b1 = "● [ 🎲 Roll Key ]" if (is_5 and action_btn_idx[0] == 1) else "[ 🎲 Roll Key ]"
        b2 = "● [ ↩ Cancel ]" if (is_5 and action_btn_idx[0] == 2) else "[ ↩ Cancel ]"

        btn_row_text = f"│   {b0}   {b1}   {b2} │"
        cw_btn = get_cwidth(btn_row_text)
        tokens.append(("class:border", "|"))
        tokens.append(("", indent))
        tokens.append(("class:selected_badge" if is_5 else "class:unselected_badge", btn_row_text))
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
        active_field[0] = (active_field[0] - 1) % 6

    @kb.add("down")
    @kb.add("tab")
    def _down(event):
        active_field[0] = (active_field[0] + 1) % 6

    @kb.add("s-tab")
    def _shift_tab(event):
        active_field[0] = (active_field[0] - 1) % 6

    @kb.add("left")
    def _left(event):
        if active_field[0] == 2:
            form_data["category_idx"] = (form_data["category_idx"] - 1) % len(CATEGORIES)
        elif active_field[0] == 5:
            action_btn_idx[0] = (action_btn_idx[0] - 1) % 3

    @kb.add("right")
    def _right(event):
        if active_field[0] == 2:
            form_data["category_idx"] = (form_data["category_idx"] + 1) % len(CATEGORIES)
        elif active_field[0] == 5:
            action_btn_idx[0] = (action_btn_idx[0] + 1) % 3

    @kb.add("<any>")
    def _type_char(event):
        field_idx = active_field[0]
        field_map = {0: "site", 1: "username", 3: "password", 4: "notes"}
        if field_idx in field_map:
            key = field_map[field_idx]
            for c in event.data:
                if c not in ["\r", "\n", "\t"]:
                    form_data[key] += c

    @kb.add("backspace")
    def _backspace(event):
        field_idx = active_field[0]
        field_map = {0: "site", 1: "username", 3: "password", 4: "notes"}
        if field_idx in field_map:
            key = field_map[field_idx]
            if form_data[key]:
                form_data[key] = form_data[key][:-1]

    @kb.add("enter")
    def _enter(event):
        if active_field[0] < 5:
            active_field[0] += 1
        else:
            if action_btn_idx[0] == 0:
                new_site = form_data["site"].strip() or "NONE"
                new_user = form_data["username"].strip() or "NONE"
                new_cat = CATEGORIES[form_data["category_idx"]]
                new_pass = form_data["password"].strip() or "NONE"
                new_notes = form_data["notes"].strip() or "NONE"

                event.app.exit(result={
                    "new_site": new_site,
                    "new_user": new_user,
                    "new_cat": new_cat,
                    "new_pass": new_pass,
                    "new_notes": new_notes,
                })
            elif action_btn_idx[0] == 1:
                form_data["password"] = generate_password(length=16, symbols_set=STANDARD_SYMBOLS)
                last_notice[0] = "✓ Generated fresh password!"
            elif action_btn_idx[0] == 2:
                event.app.exit(result=False)

    @kb.add("c-g")
    def _quick_gen(event):
        form_data["password"] = generate_password(length=16, symbols_set=STANDARD_SYMBOLS)
        last_notice[0] = "✓ Generated fresh password!"

    @kb.add("escape")
    def _cancel_esc(event):
        event.app.exit(result=False)

    menu_control = FormattedTextControl(get_edit_formatted_text)
    app = create_passbox_app(
        body_content=menu_control,
        custom_key_bindings=kb,
        full_screen=True,
        status_left=" ● EDIT CREDENTIAL ",
        hotkey_text=" [Tab/Enter] Next Field  •  [←/→] Select  •  [Ctrl+G] Roll Key  •  [Esc] Cancel ",
    )

    res = app.run()
    if isinstance(res, dict):
        success = excel_storage.update_credential(
            old_site=old_site,
            old_user=old_user,
            new_site=res["new_site"],
            new_user=res["new_user"],
            new_pass=res["new_pass"],
            new_cat=res["new_cat"],
            new_notes=res["new_notes"],
        )
        if success:
            show_notice_modal_screen(
                title="✓ CREDENTIAL UPDATED",
                message_lines=[
                    f"Service  : {res['new_site']}",
                    f"Username : {res['new_user']}",
                    f"Category : {res['new_cat']}",
                    "",
                    "Changes were saved successfully to Vault.",
                    "Press [Enter] to return...",
                ],
                status_left=" ● CREDENTIAL UPDATED ",
            )
            return True
        return False
    return False

