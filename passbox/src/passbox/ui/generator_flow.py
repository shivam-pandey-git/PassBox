"""
Password Generator Flow & Custom Studio (`passbox.ui.generator_flow`).

Provides a 3-step responsive generation journey inside the PassBox frame:
  1. Preset & Type Selection Menu (Social, Banking, Work, PIN, Custom)
  2. Custom Studio Page with Live Interactive Sliders (Strength & Length dials)
  3. Generated Password Dashboard & Action Menu (Copy, Roll Again, Save to Vault)
"""

from typing import Any, Dict, Optional

from prompt_toolkit.key_binding import KeyBindings
from prompt_toolkit.layout.controls import FormattedTextControl

from passbox.clipboard import copy_to_clipboard
from passbox.generator import (
    BANK_SAFE_SYMBOLS,
    PRESETS,
    STANDARD_SYMBOLS,
    SYMBOL_CHARS,
    generate_password,
)
from passbox.strength import evaluate_password_strength
from passbox.ui.app import (
    PRESET_MENU_ITEMS,
    STRENGTH_PRESETS,
    create_passbox_app,
    select_floating_card_menu,
)
from passbox.ui.components import (
    append_blank_frame_rows,
    append_centered_notice,
    compute_body_padding,
    get_terminal_dimensions,
)
from passbox.ui.widgets import interactive_pin_slider


def select_preset_menu(output: Optional[Any] = None) -> Optional[str]:
    """Step 1: Preset & Type Selection Menu inside the PassBox frame."""
    return select_floating_card_menu(
        menu_items=PRESET_MENU_ITEMS,
        status_left=" ● PRESETS MENU ",
        hotkey_text=" [↑/↓] Navigate  •  [Enter] Select  •  [1-7] Jump  •  [q] Back ",
        output=output,
    )


def custom_builder_studio_flow() -> Optional[Dict[str, Any]]:
    """Step 2: Custom Password Studio with Live Interactive Sliders & Dials."""
    custom_state = {
        "strength_idx": 0,  # High
        "length": 16,
    }
    selected_row = [0]  # 0: Strength, 1: Length, 2: Generate, 3: Back

    def get_studio_formatted_text():
        term_width, term_height = get_terminal_dimensions()
        inner_w, pad_top, pad_bottom = compute_body_padding(term_width, term_height, 10)
        tokens = []
        append_blank_frame_rows(tokens, pad_top, inner_w)

        st_preset = STRENGTH_PRESETS[custom_state["strength_idx"]]
        cur_len = custom_state["length"]
        card_w = min(inner_w - 4, 60 if term_width >= 72 else 36)
        pad_l = max(0, (inner_w - card_w) // 2)
        pad_r = max(0, inner_w - pad_l - card_w)
        indent = " " * pad_l

        tokens.append(("class:border", "|"))
        tokens.append(("", indent + "┌── CUSTOM PASSWORD STUDIO ───────────────────────────────┐" + (" " * pad_r)))
        tokens.append(("class:border", "|\n"))

        tokens.append(("class:border", "|"))
        tokens.append(("", indent + f"│  Active Profile: {st_preset['name']:<8} │ Length: {cur_len:>2} chars                  │" + (" " * pad_r)))
        tokens.append(("class:border", "|\n"))

        tokens.append(("class:border", "|"))
        tokens.append(("", indent + "└─────────────────────────────────────────────────────────┘" + (" " * pad_r)))
        tokens.append(("class:border", "|\n"))

        append_blank_frame_rows(tokens, 1, inner_w)

        st_labels = [
            f"[ ● {p['name']} ]" if i == custom_state["strength_idx"] else f"[ {p['name']} ]"
            for i, p in enumerate(STRENGTH_PRESETS)
        ]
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

        for row_i, label_str, active_badge, idle_badge in (
            (2, "3. 🎲 Generate Password                ", "[ Press Enter to Roll ]", "[ Ready ]"),
            (3, "4. ↩  Back to Presets Menu             ", "[ Return ]", "[ Return ]"),
        ):
            tokens.append(("class:border", "|"))
            tokens.append(("", indent))
            if selected_row[0] == row_i:
                tokens.append(("class:cursor", " ▶ "))
                tokens.append(("class:selected_title", label_str))
                tokens.append(("class:selected_badge", active_badge))
            else:
                tokens.append(("", "   "))
                tokens.append(("class:unselected_title", label_str))
                tokens.append(("class:unselected_badge", idle_badge))
            tokens.append(("", " " * pad_r))
            tokens.append(("class:border", "|\n"))

        append_blank_frame_rows(tokens, pad_bottom, inner_w)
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
        else:
            selected_row[0] += 1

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

    app = create_passbox_app(
        body_content=FormattedTextControl(get_studio_formatted_text),
        custom_key_bindings=kb,
        full_screen=True,
        status_left=" ● CUSTOM STUDIO ",
        hotkey_text=" [↑/↓] Row  •  [←/→] Adjust  •  [Enter] Roll Key  •  [q] Back ",
    )

    if app.run() == "generate":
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
    """Step 3: Generated Password Dashboard & Action Menu."""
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
                term_width, term_height = get_terminal_dimensions()
                inner_w, pad_top, pad_bottom = compute_body_padding(term_width, term_height, 12)
                tokens = []
                append_blank_frame_rows(tokens, pad_top, inner_w)

                box_width = min(inner_w - 4, max(42, len(password) + 16))
                pad_left = max(0, (inner_w - box_width) // 2)
                pad_right = max(0, inner_w - pad_left - box_width)
                indent = " " * pad_left

                for line_str in (
                    "┌" + "─" * (box_width - 2) + "┐",
                    "│" + "GENERATED PASSWORD".center(box_width - 2) + "│",
                    "│" + " " * (box_width - 2) + "│",
                ):
                    tokens.append(("class:border", "|"))
                    tokens.append(("", indent + line_str + (" " * pad_right)))
                    tokens.append(("class:border", "|\n"))

                tokens.append(("class:border", "|"))
                tokens.append(("", indent + "│"))
                tokens.append(("class:header", password.center(box_width - 2)))
                tokens.append(("", "│" + (" " * pad_right)))
                tokens.append(("class:border", "|\n"))

                for line_str in (
                    "│" + " " * (box_width - 2) + "│",
                    "└" + "─" * (box_width - 2) + "┘",
                ):
                    tokens.append(("class:border", "|"))
                    tokens.append(("", indent + line_str + (" " * pad_right)))
                    tokens.append(("class:border", "|\n"))

                score = strength_info.get("score", 0)
                rating = strength_info.get("rating", "STRONG")
                bar_len = 16
                filled = int((score / 100) * bar_len)
                meter = "█" * filled + "░" * (bar_len - filled)
                append_centered_notice(
                    tokens, f"Strength: [{meter}] {score}/100 · {rating}", inner_w
                )

                flash = last_flash_message[0]
                last_flash_message[0] = ""
                append_centered_notice(tokens, flash, inner_w)

                act_w = min(inner_w - 4, 46)
                act_l = max(0, (inner_w - act_w) // 2)
                act_r = max(0, inner_w - act_l - act_w)
                act_indent = " " * act_l

                for idx, (label, _) in enumerate(action_options):
                    is_sel = idx == selected_idx[0]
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

                append_blank_frame_rows(tokens, pad_bottom, inner_w)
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

            app = create_passbox_app(
                body_content=FormattedTextControl(get_result_formatted_text),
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
            if action == "regenerate":
                break
            if action == "save":
                _handle_add_new_credential_flow(carried_password=password)
                return


def start_generator_journey_flow() -> None:
    """Main entry point for the 3-step Password Generator journey."""
    from passbox.ui.flows import set_session_category

    preset_map = {
        "social": ("🌐 Social Media", "Social Media", STANDARD_SYMBOLS),
        "banking": ("🏦 Banking & Financial", "Banking & Financial", BANK_SAFE_SYMBOLS),
        "work": ("📧 Work & Email", "Work & Email", SYMBOL_CHARS),
        "device": ("💻 Device", "Device", None),
    }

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
            generated_password_dashboard_flow(
                {
                    "length": pin_len,
                    "include_lowercase": False,
                    "include_uppercase": False,
                    "include_numbers": True,
                    "include_symbols": False,
                    "symbols_set": None,
                }
            )
        elif preset_choice in preset_map:
            preset_key, cat_name, sym_set = preset_map[preset_choice]
            set_session_category(cat_name)
            target_preset = PRESETS[preset_key]
            generated_password_dashboard_flow(
                {
                    "length": int(target_preset["length"]),
                    "include_lowercase": bool(target_preset["include_lowercase"]),
                    "include_uppercase": bool(target_preset["include_uppercase"]),
                    "include_numbers": bool(target_preset["include_numbers"]),
                    "include_symbols": bool(target_preset["include_symbols"]),
                    "symbols_set": sym_set,
                }
            )
