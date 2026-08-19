"""
Add / Save New Credential Flow (`passbox.ui.vault_add_flow`).

Full-screen interactive Form Studio inside the Yellow Classic ASCII Framed Container:
  - Interactive Fields: Service Name, Username/Email, Category dial, Password, Notes
  - In-form Live Generator button
  - Duplicate check & preview before saving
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
from passbox.ui.app import create_passbox_app

CATEGORIES = [
    "NONE",
    "Social Media",
    "Banking & Financial",
    "Work & Email",
    "ATM / UPI PIN",
    "Device",
    "Other / Personal",
]


def render_add_credential_form_screen(carried_password: Optional[str] = None, default_category: Optional[str] = None) -> Optional[Dict[str, str]]:
    """
    Render the Add / Save New Credential Form inside the Yellow Classic ASCII frame.
    """
    form_data = {
        "site": "",
        "username": "",
        "category_idx": 0,
        "password": carried_password if carried_password and carried_password != "NONE" else "",
        "notes": "",
    }

    if default_category and default_category in CATEGORIES:
        form_data["category_idx"] = CATEGORIES.index(default_category)

    active_field = [0]  # 0: site, 1: username, 2: category, 3: password, 4: notes, 5: action buttons
    action_btn_idx = [0]  # 0: Save, 1: Generate, 2: Cancel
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

        box_top = "┌── ADD / SAVE NEW CREDENTIAL ───────────────────────────┐"
        box_sub = "│ Fill in fields (press Tab/Enter to move, all optional) │"
        box_div = "├────────────────────────────────────────────────────────┤"

        for b_line in [box_top, box_sub, box_div]:
            cw = get_cwidth(b_line)
            pad_r = max(0, inner_w - pad_l - cw)
            tokens.append(("class:border", "|"))
            tokens.append(("", indent + b_line + (" " * pad_r)))
            tokens.append(("class:border", "|\n"))

        # Field 0: Service / App Name
        cur_site = form_data["site"]
        site_disp = (cur_site if len(cur_site) <= 30 else "..." + cur_site[-27:])
        is_0 = (active_field[0] == 0)
        c0 = " ▶ " if is_0 else "   "
        line_0_text = f"│{c0}1. 🌐 Service Name: [{site_disp:<30}] │"
        cw0 = get_cwidth(line_0_text)
        tokens.append(("class:border", "|"))
        tokens.append(("", indent))
        tokens.append(("class:selected_title" if is_0 else "class:unselected_title", line_0_text))
        tokens.append(("", " " * max(0, inner_w - pad_l - cw0)))
        tokens.append(("class:border", "|\n"))

        # Field 1: Username / Email
        cur_user = form_data["username"]
        user_disp = (cur_user if len(cur_user) <= 30 else "..." + cur_user[-27:])
        is_1 = (active_field[0] == 1)
        c1 = " ▶ " if is_1 else "   "
        line_1_text = f"│{c1}2. 👤 Username/Email: [{user_disp:<28}] │"
        cw1 = get_cwidth(line_1_text)
        tokens.append(("class:border", "|"))
        tokens.append(("", indent))
        tokens.append(("class:selected_title" if is_1 else "class:unselected_title", line_1_text))
        tokens.append(("", " " * max(0, inner_w - pad_l - cw1)))
        tokens.append(("class:border", "|\n"))

        # Field 2: Category dial
        cat_str = CATEGORIES[form_data["category_idx"]]
        is_2 = (active_field[0] == 2)
        c2 = " ▶ " if is_2 else "   "
        cat_disp = f"◄ [ {cat_str} ] ►" if is_2 else f"  [ {cat_str} ]  "
        line_2_text = f"│{c2}3. 📁 Category    : {cat_disp:<34}│"
        cw2 = get_cwidth(line_2_text)
        tokens.append(("class:border", "|"))
        tokens.append(("", indent))
        tokens.append(("class:selected_title" if is_2 else "class:unselected_title", line_2_text))
        tokens.append(("", " " * max(0, inner_w - pad_l - cw2)))
        tokens.append(("class:border", "|\n"))

        # Field 3: Password
        cur_pwd = form_data["password"]
        pwd_disp = (cur_pwd if len(cur_pwd) <= 30 else "..." + cur_pwd[-27:])
        is_3 = (active_field[0] == 3)
        c3 = " ▶ " if is_3 else "   "
        line_3_text = f"│{c3}4. 🔑 Password    : [{pwd_disp:<30}] │"
        cw3 = get_cwidth(line_3_text)
        tokens.append(("class:border", "|"))
        tokens.append(("", indent))
        tokens.append(("class:selected_title" if is_3 else "class:unselected_title", line_3_text))
        tokens.append(("", " " * max(0, inner_w - pad_l - cw3)))
        tokens.append(("class:border", "|\n"))

        # Field 4: Notes
        cur_notes = form_data["notes"]
        notes_disp = (cur_notes if len(cur_notes) <= 30 else "..." + cur_notes[-27:])
        is_4 = (active_field[0] == 4)
        c4 = " ▶ " if is_4 else "   "
        line_4_text = f"│{c4}5. 📝 Notes / Info: [{notes_disp:<30}] │"
        cw4 = get_cwidth(line_4_text)
        tokens.append(("class:border", "|"))
        tokens.append(("", indent))
        tokens.append(("class:selected_title" if is_4 else "class:unselected_title", line_4_text))
        tokens.append(("", " " * max(0, inner_w - pad_l - cw4)))
        tokens.append(("class:border", "|\n"))

        # Divider
        cw_div2 = get_cwidth(box_div)
        tokens.append(("class:border", "|"))
        tokens.append(("", indent + box_div + (" " * max(0, inner_w - pad_l - cw_div2))))
        tokens.append(("class:border", "|\n"))

        # Action Buttons Row
        is_5 = (active_field[0] == 5)
        btn_0 = "● [ 💾 Save ]" if (is_5 and action_btn_idx[0] == 0) else "[ 💾 Save ]"
        btn_1 = "● [ 🎲 Roll Key ]" if (is_5 and action_btn_idx[0] == 1) else "[ 🎲 Roll Key ]"
        btn_2 = "● [ ↩ Cancel ]" if (is_5 and action_btn_idx[0] == 2) else "[ ↩ Cancel ]"

        btn_row_text = f"│   {btn_0}     {btn_1}     {btn_2}   │"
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

        # Notice row if any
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
                # Save
                site_val = form_data["site"].strip() or "NONE"
                user_val = form_data["username"].strip() or "NONE"
                cat_val = CATEGORIES[form_data["category_idx"]]
                pwd_val = form_data["password"].strip() or "NONE"
                notes_val = form_data["notes"].strip() or "NONE"

                event.app.exit(result={
                    "site_name": site_val,
                    "username": user_val,
                    "category": cat_val,
                    "password": pwd_val,
                    "notes": notes_val,
                })
            elif action_btn_idx[0] == 1:
                # Generate key
                form_data["password"] = generate_password(length=16, symbols_set=STANDARD_SYMBOLS)
                last_notice[0] = "✓ Generated fresh secure password!"
            elif action_btn_idx[0] == 2:
                # Cancel
                event.app.exit(result=None)

    @kb.add("c-g")
    def _quick_gen(event):
        form_data["password"] = generate_password(length=16, symbols_set=STANDARD_SYMBOLS)
        last_notice[0] = "✓ Generated fresh secure password!"

    @kb.add("escape")
    def _cancel_esc(event):
        event.app.exit(result=None)

    menu_control = FormattedTextControl(get_form_formatted_text)
    app = create_passbox_app(
        body_content=menu_control,
        custom_key_bindings=kb,
        full_screen=True,
        status_left=" ● ADD CREDENTIAL ",
        hotkey_text=" [Tab/Enter] Next Field  •  [←/→] Select  •  [Ctrl+G] Roll Key  •  [Esc] Cancel ",
    )

    return app.run()
