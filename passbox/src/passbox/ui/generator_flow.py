"""
Password Generator Flow & Custom Studio (`passbox.ui.generator_flow`).

Provides a seamless 3-step responsive generation journey with Yellow Classic ASCII Borders:
  1. Preset & Type Selection Menu (Social, Banking, Work, PIN, Custom)
  2. Custom Studio Page with Live Interactive Sliders (Strength & Length dials)
  3. Generated Password Dashboard & Action Menu (Copy, Roll Again, Save to Vault)
"""

import shutil
from typing import Optional, Dict, Any, List
from prompt_toolkit.application import Application
from prompt_toolkit.application.current import get_app
from prompt_toolkit.layout import Layout, HSplit, Window
from prompt_toolkit.layout.controls import FormattedTextControl
from prompt_toolkit.key_binding import KeyBindings

from passbox.generator import (
    generate_password,
    PRESETS,
    STANDARD_SYMBOLS,
    BANK_SAFE_SYMBOLS,
    SYMBOL_CHARS,
)
from passbox.strength import evaluate_password_strength
from passbox.clipboard import copy_to_clipboard
from passbox.ui.app import create_passbox_app, select_floating_card_menu
from passbox.ui.widgets import interactive_pin_slider

PRESET_MENU_ITEMS = [
    {"key": "custom", "icon": "🛠️", "title": "Create Custom Password", "badge": "Live Sliders & Dials"},
    {"key": "social", "icon": "🌐", "title": "Social Media", "badge": "16 chars · Standard"},
    {"key": "banking", "icon": "🏦", "title": "Banking & Financial", "badge": "14 chars · Safe Symbols"},
    {"key": "work", "icon": "📧", "title": "Work & Email", "badge": "20 chars · High Entropy"},
    {"key": "pin", "icon": "💳", "title": "ATM / UPI PIN", "badge": "4/6/8 Digits Numeric"},
    {"key": "device", "icon": "💻", "title": "Device", "badge": "12 chars · Alphanumeric"},
    {"key": "back", "icon": "↩", "title": "Back to Main Menu", "badge": "Main Dashboard"},
]

STRENGTH_PRESETS = [
    {
        "name": "Low",
        "desc": "Letters only (a-z, A-Z)",
        "include_lowercase": True,
        "include_uppercase": True,
        "include_numbers": False,
        "include_symbols": False,
    },
    {
        "name": "Medium",
        "desc": "Letters + Numbers (a-z, A-Z, 0-9)",
        "include_lowercase": True,
        "include_uppercase": True,
        "include_numbers": True,
        "include_symbols": False,
    },
    {
        "name": "High",
        "desc": "Letters + Numbers + Symbols (All Sets)",
        "include_lowercase": True,
        "include_uppercase": True,
        "include_numbers": True,
        "include_symbols": True,
    },
]


def select_preset_menu(output: Optional[Any] = None) -> Optional[str]:
    """
    Step 1: Preset & Type Selection Menu with Yellow Classic ASCII Borders.
    """
    return select_floating_card_menu(
        menu_items=PRESET_MENU_ITEMS,
        status_left=" ● PRESETS MENU ",
        hotkey_text=" [↑/↓] Navigate  •  [Enter] Select  •  [1-7] Jump  •  [q] Back ",
        output=output,
    )


def custom_builder_studio_flow() -> Optional[Dict[str, Any]]:
    """
    Step 2: Custom Password Studio with Live Interactive Sliders & Dials (Yellow ASCII Borders).
    """
    custom_state = {
        "strength_idx": 2,  # High
        "length": 16,
    }

    selected_row = [0]  # 0: Strength, 1: Length, 2: Generate, 3: Back

    def get_studio_formatted_text():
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
        content_rows = 10  # studio card rows

        available_body_rows = max(content_rows, term_height - header_rows - footer_rows)
        extra_rows = max(0, available_body_rows - content_rows)
        pad_top = extra_rows // 2
        pad_bottom = extra_rows - pad_top

        # Top padding rows with yellow side borders
        for _ in range(pad_top):
            tokens.append(("class:border", "|"))
            tokens.append(("", " " * inner_w))
            tokens.append(("class:border", "|\n"))

        st_preset = STRENGTH_PRESETS[custom_state["strength_idx"]]
        cur_len = custom_state["length"]
        card_w = min(inner_w - 4, 60 if term_width >= 72 else 36)
        pad_l = max(0, (inner_w - card_w) // 2)
        pad_r = max(0, inner_w - pad_l - card_w)
        indent = " " * pad_l

        # Card Header inside frame
        tokens.append(("class:border", "|"))
        tokens.append(("", indent + "┌── CUSTOM PASSWORD STUDIO ───────────────────────────────┐" + (" " * pad_r)))
        tokens.append(("class:border", "|\n"))

        tokens.append(("class:border", "|"))
        tokens.append(("", indent + f"│  Active Profile: {st_preset['name']:<8} │ Length: {cur_len:>2} chars                  │" + (" " * pad_r)))
        tokens.append(("class:border", "|\n"))

        tokens.append(("class:border", "|"))
        tokens.append(("", indent + "└─────────────────────────────────────────────────────────┘" + (" " * pad_r)))
        tokens.append(("class:border", "|\n"))

        # Blank row
        tokens.append(("class:border", "|"))
        tokens.append(("", " " * inner_w))
        tokens.append(("class:border", "|\n"))

        # Row 0: Strength Selector
        st_labels = []
        for i, p in enumerate(STRENGTH_PRESETS):
            if i == custom_state["strength_idx"]:
                st_labels.append(f"[ ● {p['name']} ]")
            else:
                st_labels.append(f"[ {p['name']} ]")
        st_dial = " ── ".join(st_labels)

        tokens.append(("class:border", "|"))
        tokens.append(("", indent))
        if selected_row[0] == 0:
            tokens.append(("class:cursor", " ▶ "))
            tokens.append(("class:selected_title", "1. 📊 Strength Level : "))
            tokens.append(("class:selected_badge", f"◄  {st_dial}  ►"))
        else:
            tokens.append(("", "   "))
            tokens.append(("class:unselected_title", "1. 📊 Strength Level : "))
            tokens.append(("class:unselected_badge", f"   {st_dial}   "))
        tokens.append(("", " " * pad_r))
        tokens.append(("class:border", "|\n"))

        # Row 1: Length Slider
        slider_len = 20
        pct = (cur_len - 6) / (64 - 6)
        knob_pos = int(pct * (slider_len - 1))
        slider_bar = "─" * knob_pos + "●" + "─" * (slider_len - 1 - knob_pos)

        tokens.append(("class:border", "|"))
        tokens.append(("", indent))
        if selected_row[0] == 1:
            tokens.append(("class:cursor", " ▶ "))
            tokens.append(("class:selected_title", "2. 📏 Password Length: "))
            tokens.append(("class:selected_badge", f"◄ [ {cur_len:>2} chars ] {slider_bar} ►"))
        else:
            tokens.append(("", "   "))
            tokens.append(("class:unselected_title", "2. 📏 Password Length: "))
            tokens.append(("class:unselected_badge", f"  [ {cur_len:>2} chars ] {slider_bar}  "))
        tokens.append(("", " " * pad_r))
        tokens.append(("class:border", "|\n"))

        # Row 2: Generate Action
        tokens.append(("class:border", "|"))
        tokens.append(("", indent))
        if selected_row[0] == 2:
            tokens.append(("class:cursor", " ▶ "))
            tokens.append(("class:selected_title", "3. 🎲 Generate Password                "))
            tokens.append(("class:selected_badge", "[ Press Enter to Roll ]"))
        else:
            tokens.append(("", "   "))
            tokens.append(("class:unselected_title", "3. 🎲 Generate Password                "))
            tokens.append(("class:unselected_badge", "[ Ready ]"))
        tokens.append(("", " " * pad_r))
        tokens.append(("class:border", "|\n"))

        # Row 3: Back Action
        tokens.append(("class:border", "|"))
        tokens.append(("", indent))
        if selected_row[0] == 3:
            tokens.append(("class:cursor", " ▶ "))
            tokens.append(("class:selected_title", "4. ↩  Back to Presets Menu             "))
            tokens.append(("class:selected_badge", "[ Return ]"))
        else:
            tokens.append(("", "   "))
            tokens.append(("class:unselected_title", "4. ↩  Back to Presets Menu             "))
            tokens.append(("class:unselected_badge", "[ Return ]"))
        tokens.append(("", " " * pad_r))
        tokens.append(("class:border", "|\n"))

        # Bottom padding rows with yellow side borders
        for _ in range(pad_bottom):
            tokens.append(("class:border", "|"))
            tokens.append(("", " " * inner_w))
            tokens.append(("class:border", "|\n"))

        return tokens

    kb = KeyBindings()

    @kb.add("up")
    @kb.add("k")
    def _up(event):
        selected_row[0] = (selected_row[0] - 1) % 4

    @kb.add("down")
    @kb.add("j")
    def _down(event):
        selected_row[0] = (selected_row[0] + 1) % 4

    @kb.add("left")
    @kb.add("h")
    @kb.add("-")
    def _left(event):
        if selected_row[0] == 0:
            custom_state["strength_idx"] = max(0, custom_state["strength_idx"] - 1)
        elif selected_row[0] == 1:
            custom_state["length"] = max(6, custom_state["length"] - 1)

    @kb.add("right")
    @kb.add("l")
    @kb.add("+")
    @kb.add("=")
    def _right(event):
        if selected_row[0] == 0:
            custom_state["strength_idx"] = min(len(STRENGTH_PRESETS) - 1, custom_state["strength_idx"] + 1)
        elif selected_row[0] == 1:
            custom_state["length"] = min(64, custom_state["length"] + 1)

    @kb.add("enter")
    def _enter(event):
        if selected_row[0] == 2:
            event.app.exit(result="generate")
        elif selected_row[0] == 3:
            event.app.exit(result="back")
        elif selected_row[0] == 0:
            selected_row[0] = 1
        elif selected_row[0] == 1:
            selected_row[0] = 2

    @kb.add("1")
    def _jump_1(event):
        selected_row[0] = 0

    @kb.add("2")
    def _jump_2(event):
        selected_row[0] = 1

    @kb.add("3")
    def _jump_3(event):
        event.app.exit(result="generate")

    @kb.add("4")
    def _jump_4(event):
        event.app.exit(result="back")

    @kb.add("q")
    @kb.add("c-c")
    @kb.add("escape")
    def _quit(event):
        event.app.exit(result="back")

    menu_control = FormattedTextControl(get_studio_formatted_text)
    app = create_passbox_app(
        body_content=menu_control,
        custom_key_bindings=kb,
        full_screen=True,
        status_left=" ● CUSTOM STUDIO ",
        hotkey_text=" [↑/↓] Row  •  [←/→] Adjust  •  [Enter] Roll Key  •  [q] Back ",
    )

    action = app.run()

    if action == "generate":
        p = STRENGTH_PRESETS[custom_state["strength_idx"]]
        return {
            "length": custom_state["length"],
            "include_lowercase": p["include_lowercase"],
            "include_uppercase": p["include_uppercase"],
            "include_numbers": p["include_numbers"],
            "include_symbols": p["include_symbols"],
            "symbols_set": None,
        }
    return None


def generated_password_dashboard_flow(gen_params: Dict[str, Any]) -> None:
    """
    Step 3: Generated Password Dashboard & Action Menu with Yellow Classic ASCII Borders.
    """
    from passbox.ui.flows import _handle_add_new_credential_flow

    action_options = [
        ("📋 Copy to Clipboard", "copy"),
        ("🔄 Generate Again", "regenerate"),
        ("💾 Save to Vault", "save"),
        ("↩  Back to Generator Menu", "back"),
    ]

    selected_idx = [0]
    last_flash_message = [""]

    while True:
        password = generate_password(
            length=int(gen_params["length"]),
            include_lowercase=bool(gen_params.get("include_lowercase", True)),
            include_uppercase=bool(gen_params.get("include_uppercase", True)),
            include_numbers=bool(gen_params.get("include_numbers", True)),
            include_symbols=bool(gen_params.get("include_symbols", True)),
            symbols_set=gen_params.get("symbols_set"),
        )
        strength_info = evaluate_password_strength(password)

        while True:
            def get_result_formatted_text():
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
                content_rows = 12

                available_body_rows = max(content_rows, term_height - header_rows - footer_rows)
                extra_rows = max(0, available_body_rows - content_rows)
                pad_top = extra_rows // 2
                pad_bottom = extra_rows - pad_top

                # Top padding rows with yellow side borders
                for _ in range(pad_top):
                    tokens.append(("class:border", "|"))
                    tokens.append(("", " " * inner_w))
                    tokens.append(("class:border", "|\n"))

                box_width = min(inner_w - 4, max(42, len(password) + 16))
                pad_left = max(0, (inner_w - box_width) // 2)
                pad_right = max(0, inner_w - pad_left - box_width)
                indent = " " * pad_left

                # Top border of password box
                tokens.append(("class:border", "|"))
                tokens.append(("", indent + "┌" + "─" * (box_width - 2) + "┐" + (" " * pad_right)))
                tokens.append(("class:border", "|\n"))

                tokens.append(("class:border", "|"))
                tokens.append(("", indent + "│" + "GENERATED PASSWORD".center(box_width - 2) + "│" + (" " * pad_right)))
                tokens.append(("class:border", "|\n"))

                tokens.append(("class:border", "|"))
                tokens.append(("", indent + "│" + " " * (box_width - 2) + "│" + (" " * pad_right)))
                tokens.append(("class:border", "|\n"))

                # Glowing Password in center
                pwd_centered = password.center(box_width - 2)
                tokens.append(("class:border", "|"))
                tokens.append(("", indent + "│"))
                tokens.append(("class:header", pwd_centered))
                tokens.append(("", "│" + (" " * pad_right)))
                tokens.append(("class:border", "|\n"))

                tokens.append(("class:border", "|"))
                tokens.append(("", indent + "│" + " " * (box_width - 2) + "│" + (" " * pad_right)))
                tokens.append(("class:border", "|\n"))

                tokens.append(("class:border", "|"))
                tokens.append(("", indent + "└" + "─" * (box_width - 2) + "┘" + (" " * pad_right)))
                tokens.append(("class:border", "|\n"))

                # Strength & Entropy line
                score = strength_info.get("score", 0)
                rating = strength_info.get("rating", "STRONG")
                bar_len = 16
                filled = int((score / 100) * bar_len)
                meter = "█" * filled + "░" * (bar_len - filled)

                info_line = f"Strength: [{meter}] {score}/100 · {rating}"
                info_pad = max(0, (inner_w - len(info_line)) // 2)
                info_rem = max(0, inner_w - info_pad - len(info_line))
                tokens.append(("class:border", "|"))
                tokens.append(("", (" " * info_pad)))
                tokens.append(("class:selected_badge", info_line))
                tokens.append(("", (" " * info_rem)))
                tokens.append(("class:border", "|\n"))

                # Flash message if any
                tokens.append(("class:border", "|"))
                if last_flash_message[0]:
                    flash_pad = max(0, (inner_w - len(last_flash_message[0])) // 2)
                    flash_rem = max(0, inner_w - flash_pad - len(last_flash_message[0]))
                    tokens.append(("", (" " * flash_pad)))
                    tokens.append(("class:selected_badge", f"{last_flash_message[0]}"))
                    tokens.append(("", (" " * flash_rem)))
                    last_flash_message[0] = ""
                else:
                    tokens.append(("", " " * inner_w))
                tokens.append(("class:border", "|\n"))

                # Action Items
                act_w = min(inner_w - 4, 46)
                act_l = max(0, (inner_w - act_w) // 2)
                act_r = max(0, inner_w - act_l - act_w)
                act_indent = " " * act_l

                for idx, (label, _) in enumerate(action_options):
                    is_sel = (idx == selected_idx[0])
                    tokens.append(("class:border", "|"))
                    tokens.append(("", act_indent))
                    if is_sel:
                        tokens.append(("class:cursor", "  ▶  "))
                        tokens.append(("class:selected_title", f"{label:<36}"))
                    else:
                        tokens.append(("", "     "))
                        tokens.append(("class:unselected_title", f"{label:<36}"))
                    tokens.append(("", " " * act_r))
                    tokens.append(("class:border", "|\n"))

                # Bottom padding rows with yellow side borders
                for _ in range(pad_bottom):
                    tokens.append(("class:border", "|"))
                    tokens.append(("", " " * inner_w))
                    tokens.append(("class:border", "|\n"))

                return tokens

            kb = KeyBindings()

            @kb.add("up")
            @kb.add("k")
            def _up(event):
                selected_idx[0] = (selected_idx[0] - 1) % len(action_options)

            @kb.add("down")
            @kb.add("j")
            def _down(event):
                selected_idx[0] = (selected_idx[0] + 1) % len(action_options)

            @kb.add("space")
            def _space_regen(event):
                event.app.exit(result="regenerate")

            @kb.add("c")
            def _quick_copy(event):
                event.app.exit(result="copy")

            @kb.add("s")
            def _quick_save(event):
                event.app.exit(result="save")

            @kb.add("enter")
            def _enter(event):
                event.app.exit(result=action_options[selected_idx[0]][1])

            @kb.add("q")
            @kb.add("c-c")
            @kb.add("escape")
            def _quit(event):
                event.app.exit(result="back")

            menu_control = FormattedTextControl(get_result_formatted_text)
            app = create_passbox_app(
                body_content=menu_control,
                custom_key_bindings=kb,
                full_screen=True,
                status_left=" ● KEY GENERATED ",
                hotkey_text=" [Space] Roll  •  [C] Copy  •  [S] Save  •  [q] Back ",
            )

            action = app.run()

            if action is None or action == "back":
                return

            if action == "copy":
                _, msg = copy_to_clipboard(password)
                last_flash_message[0] = f"✓ {msg}"
                continue

            elif action == "regenerate":
                break

            elif action == "save":
                _handle_add_new_credential_flow(carried_password=password)
                return


def start_generator_journey_flow() -> None:
    """
    Main entry point for the 3-step Password Generator journey.
    """
    from passbox.ui.flows import set_session_category

    while True:
        preset_choice = select_preset_menu()

        if preset_choice is None or preset_choice == "back":
            return

        if preset_choice == "custom":
            gen_params = custom_builder_studio_flow()
            if gen_params is not None:
                generated_password_dashboard_flow(gen_params)
        elif preset_choice == "pin":
            set_session_category("ATM / UPI PIN")
            pin_len = interactive_pin_slider(default_len=4)
            gen_params = {
                "length": pin_len,
                "include_lowercase": False,
                "include_uppercase": False,
                "include_numbers": True,
                "include_symbols": False,
                "symbols_set": None,
            }
            generated_password_dashboard_flow(gen_params)
        elif preset_choice in ["social", "banking", "work", "device"]:
            preset_map = {
                "social": ("🌐 Social Media", "Social Media", STANDARD_SYMBOLS),
                "banking": ("🏦 Banking & Financial", "Banking & Financial", BANK_SAFE_SYMBOLS),
                "work": ("📧 Work & Email", "Work & Email", SYMBOL_CHARS),
                "device": ("💻 Device", "Device", None),
            }
            _, cat_name, sym_set = preset_map[preset_choice]
            set_session_category(cat_name)
            target_preset = PRESETS[preset_map[preset_choice][0]]
            gen_params = {
                "length": int(target_preset["length"]),
                "include_lowercase": bool(target_preset["include_lowercase"]),
                "include_uppercase": bool(target_preset["include_uppercase"]),
                "include_numbers": bool(target_preset["include_numbers"]),
                "include_symbols": bool(target_preset["include_symbols"]),
                "symbols_set": sym_set,
            }
            generated_password_dashboard_flow(gen_params)


def generate_single_password_interactive() -> str:
    """
    Prompt user to select a preset or custom build via full-screen UI and return generated password.
    """
    from passbox.ui.flows import set_session_category

    preset_choice = select_preset_menu()
    if preset_choice is None or preset_choice == "back":
        return "NONE"

    if preset_choice == "custom":
        gen_params = custom_builder_studio_flow()
        if gen_params is None:
            return "NONE"
        return generate_password(
            length=int(gen_params["length"]),
            include_lowercase=bool(gen_params["include_lowercase"]),
            include_uppercase=bool(gen_params["include_uppercase"]),
            include_numbers=bool(gen_params["include_numbers"]),
            include_symbols=bool(gen_params["include_symbols"]),
            symbols_set=None,
        )
    elif preset_choice == "pin":
        set_session_category("ATM / UPI PIN")
        pin_len = interactive_pin_slider(default_len=4)
        return generate_password(
            length=pin_len,
            include_lowercase=False,
            include_uppercase=False,
            include_numbers=True,
            include_symbols=False,
        )
    elif preset_choice in ["social", "banking", "work", "device"]:
        preset_map = {
            "social": ("🌐 Social Media", "Social Media", STANDARD_SYMBOLS),
            "banking": ("🏦 Banking & Financial", "Banking & Financial", BANK_SAFE_SYMBOLS),
            "work": ("📧 Work & Email", "Work & Email", SYMBOL_CHARS),
            "device": ("💻 Device", "Device", None),
        }
        _, cat_name, sym_set = preset_map[preset_choice]
        set_session_category(cat_name)
        target_preset = PRESETS[preset_map[preset_choice][0]]
        return generate_password(
            length=int(target_preset["length"]),
            include_lowercase=bool(target_preset["include_lowercase"]),
            include_uppercase=bool(target_preset["include_uppercase"]),
            include_numbers=bool(target_preset["include_numbers"]),
            include_symbols=bool(target_preset["include_symbols"]),
            symbols_set=sym_set,
        )
    return "NONE"
