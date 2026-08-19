"""
PassBox Interactive Terminal Application (`passbox.ui.app`).

Runs a Single Long-Lived prompt_toolkit Application session with Zero-Flicker State Routing:
  - Zone A: Responsive Header Box (+------------------+) [PERSISTENT]
  - Zone B: Dynamic Interactive Body Box (+------------------+) [STATE-DRIVEN SWAP]
  - Zone C: Pinned Persistent Footer Box (+------------------+) [PERSISTENT & CONTEXTUAL]
"""

import shutil
from typing import Optional, Any, List, Dict, Tuple
from prompt_toolkit.application import Application
from prompt_toolkit.application.current import get_app
from prompt_toolkit.layout import Layout, HSplit, Window
from prompt_toolkit.layout.controls import FormattedTextControl
from prompt_toolkit.key_binding import KeyBindings
from prompt_toolkit.styles import Style

from passbox.ui.theme import BITROSTER, MICRO_BLOCK_LOGO, SUBTITLE_TEXT
from passbox.generator import (
    generate_password,
    PRESETS,
    STANDARD_SYMBOLS,
    BANK_SAFE_SYMBOLS,
    SYMBOL_CHARS,
)
from passbox.strength import evaluate_password_strength
from passbox.clipboard import copy_to_clipboard
from passbox import excel_storage

APP_STYLE = Style.from_dict({
    "border": "#ffff00 bold",
    "header": "#00ffff bold",
    "logo_top": "#888888 bold",
    "logo_bottom": "#ffd700 bold",
    "subtitle": "#a0a0a0",
    "cursor": "#00ffff bold",
    "icon": "#ffffff",
    "selected_title": "#ffffff bold",
    "selected_badge": "#ffd700 bold",
    "unselected_title": "#888888",
    "unselected_badge": "#555555",
    "status_left": "#55ff55 bold",
    "status_right": "#ffffff",
    "hotkey": "#ffff00 bold",
})

MAIN_MENU_ITEMS: List[dict] = [
    {"key": "generate", "num": "1", "icon": "🎲", "title": "Generate Password", "badge": "Presets & Custom"},
    {"key": "strength", "num": "2", "icon": "💪", "title": "Check Password Strength", "badge": "Entropy Analyzer"},
    {"key": "vault", "num": "3", "icon": "🔐", "title": "PassBox Vault", "badge": "Logins & Security"},
    {"key": "settings", "num": "4", "icon": "⚙️", "title": "Settings & Security", "badge": "Master Auth & Export"},
    {"key": "exit", "num": "5", "icon": "🚪", "title": "Exit Application", "badge": "Quit PassBox"},
]

PRESET_MENU_ITEMS: List[dict] = [
    {"key": "custom", "num": "1", "icon": "🛠️", "title": "Create Custom Password", "badge": "Live Sliders & Dials"},
    {"key": "social", "num": "2", "icon": "🌐", "title": "Social Media", "badge": "16 chars · Standard"},
    {"key": "banking", "num": "3", "icon": "🏦", "title": "Banking & Financial", "badge": "14 chars · Safe Symbols"},
    {"key": "work", "num": "4", "icon": "📧", "title": "Work & Email", "badge": "20 chars · High Entropy"},
    {"key": "pin", "num": "5", "icon": "💳", "title": "ATM / UPI PIN", "badge": "4/6/8 Digits Numeric"},
    {"key": "device", "num": "6", "icon": "💻", "title": "Device", "badge": "12 chars · Alphanumeric"},
    {"key": "back", "num": "7", "icon": "↩", "title": "Back to Main Menu", "badge": "Main Dashboard"},
]

VAULT_MENU_ITEMS: List[dict] = [
    {"key": "add", "num": "1", "icon": "➕", "title": "Add / Save Credential", "badge": "New Entry"},
    {"key": "search", "num": "2", "icon": "👁️", "title": "View & Search Vault", "badge": "Find & Reveal"},
    {"key": "audit", "num": "3", "icon": "🛡️", "title": "Security Health Audit", "badge": "Score & Issues"},
    {"key": "category", "num": "4", "icon": "📁", "title": "Filter by Category", "badge": "Category View"},
    {"key": "export", "num": "5", "icon": "💾", "title": "Export Backup", "badge": "JSON / CSV"},
    {"key": "import", "num": "6", "icon": "📥", "title": "Import / Restore", "badge": "JSON / CSV"},
    {"key": "back", "num": "7", "icon": "↩", "title": "Back to Main Menu", "badge": "Main Dashboard"},
]

SETTINGS_MENU_ITEMS: List[dict] = [
    {"key": "password", "num": "1", "icon": "🔑", "title": "Change Master Password", "badge": "Security Key"},
    {"key": "export", "num": "2", "icon": "💾", "title": "Export Vault Backup", "badge": "JSON / CSV"},
    {"key": "import", "num": "3", "icon": "📥", "title": "Import / Restore Vault", "badge": "JSON / CSV"},
    {"key": "back", "num": "4", "icon": "↩", "title": "Back to Main Menu", "badge": "Main Dashboard"},
]

EXPORT_MENU_ITEMS: List[dict] = [
    {"key": "json", "num": "1", "icon": "📄", "title": "JSON Backup (.json)", "badge": "Full Vault Export"},
    {"key": "csv", "num": "2", "icon": "📊", "title": "CSV Spreadsheet (.csv)", "badge": "Excel Compatible"},
    {"key": "back", "num": "3", "icon": "↩", "title": "Back", "badge": "Return"},
]

STRENGTH_PRESETS = [
    {"name": "Low", "desc": "Letters only (a-z, A-Z)", "include_lowercase": True, "include_uppercase": True, "include_numbers": False, "include_symbols": False},
    {"name": "Medium", "desc": "Letters + Numbers (a-z, A-Z, 0-9)", "include_lowercase": True, "include_uppercase": True, "include_numbers": True, "include_symbols": False},
    {"name": "High", "desc": "Letters + Numbers + Symbols (All Sets)", "include_lowercase": True, "include_uppercase": True, "include_numbers": True, "include_symbols": True},
]

RESULT_ACTION_ITEMS = [
    {"key": "copy", "icon": "📋", "title": "Copy to Clipboard"},
    {"key": "regenerate", "icon": "🔄", "title": "Generate Again"},
    {"key": "save", "icon": "💾", "title": "Save to Vault"},
    {"key": "back", "icon": "↩", "title": "Back to Generator"},
]

CHECKER_ACTION_ITEMS = [
    {"key": "test_again", "num": "1", "icon": "🔄", "title": "Test Another Password", "badge": "Evaluate"},
    {"key": "copy", "num": "2", "icon": "📋", "title": "Copy Evaluated Password", "badge": "Clipboard"},
    {"key": "save", "num": "3", "icon": "💾", "title": "Save to Vault", "badge": "New Entry"},
    {"key": "back", "num": "4", "icon": "↩", "title": "Back to Main Menu", "badge": "Main Hub"},
]


class PassBoxState:
    """Global interactive UI state machine."""
    def __init__(self):
        self.view_stack: List[str] = ["main"]
        self.selected: Dict[str, int] = {
            "main": 0,
            "presets": 0,
            "vault": 0,
            "settings": 0,
            "export": 0,
            "category": 0,
            "result": 0,
            "custom_row": 0,
            "checker": 0,
        }
        self.custom_strength_idx: int = 2  # High
        self.custom_length: int = 16
        self.last_gen_params: Dict[str, Any] = {}
        self.generated_password: str = ""
        self.strength_info: Dict[str, Any] = {}
        self.evaluated_password: str = ""
        self.evaluated_strength_info: Dict[str, Any] = {}
        self.flash_message: str = ""
        self.active_category_items: List[dict] = []
        self.exit_action: Optional[Tuple[str, Any]] = None


    @property
    def current_view(self) -> str:
        return self.view_stack[-1] if self.view_stack else "main"

    def push_view(self, view: str):
        self.view_stack.append(view)
        if view not in self.selected:
            self.selected[view] = 0

    def pop_view(self) -> Optional[str]:
        if len(self.view_stack) > 1:
            return self.view_stack.pop()
        return None


from prompt_toolkit.utils import get_cwidth


def create_framed_header_window():
    """Zone A: Responsive Header Box with Yellow Classic ASCII Borders."""
    def _render_header():
        try:
            term_width = get_app().output.get_size().columns
        except Exception:
            term_width = shutil.get_terminal_size(fallback=(80, 24)).columns

        inner_w = max(10, term_width - 2)
        border_top = "+" + ("-" * inner_w) + "+\n"
        border_div = "+" + ("-" * inner_w) + "+"

        tokens = [("class:border", border_top)]

        if term_width < 72:
            for idx, line in enumerate(MICRO_BLOCK_LOGO):
                cw = get_cwidth(line)
                pad_l = max(0, (inner_w - cw) // 2)
                pad_r = max(0, inner_w - pad_l - cw)
                tokens.append(("class:border", "|"))
                tokens.append(("", " " * pad_l))
                tokens.append(("class:logo_top" if idx == 0 else "class:logo_bottom", line))
                tokens.append(("", " " * pad_r))
                tokens.append(("class:border", "|\n"))
        else:
            text = "PASSBOX"
            spacing = 2
            dot_height = 28
            char_width = 16
            spacer = " " * spacing
            braille_weights = [
                [0x01, 0x08], [0x02, 0x10], [0x04, 0x20], [0x40, 0x80]
            ]
            num_chars = sum(1 for c in text if c in BITROSTER)
            cells_per_char = char_width // 2
            visual_len = (num_chars * cells_per_char) + (max(0, num_chars - 1) * spacing)
            pad_l = max(0, (inner_w - visual_len) // 2)
            pad_r = max(0, inner_w - pad_l - visual_len)

            for line_idx, row_start in enumerate(range(0, dot_height, 4)):
                rendered_chars = []
                for char in text:
                    if char not in BITROSTER:
                        continue
                    matrix = BITROSTER[char]
                    glyph_slice = ""
                    for col_start in range(0, char_width, 2):
                        byte_code = 0
                        for dy in range(4):
                            for dx in range(2):
                                y = row_start + dy
                                x = col_start + dx
                                if y < dot_height and x < char_width and matrix[y][x] == 1:
                                    byte_code |= braille_weights[dy][dx]
                        glyph_slice += chr(0x2800 + byte_code)
                    rendered_chars.append(glyph_slice)

                line_str = spacer.join(rendered_chars)
                cw = get_cwidth(line_str)
                pad_l_line = max(0, (inner_w - cw) // 2)
                pad_r_line = max(0, inner_w - pad_l_line - cw)

                tokens.append(("class:border", "|"))
                tokens.append(("", " " * pad_l_line))
                tokens.append(("class:logo_top" if line_idx < 3 else "class:logo_bottom", line_str))
                tokens.append(("", " " * pad_r_line))
                tokens.append(("class:border", "|\n"))

        # Subtitle Row
        sub_cw = get_cwidth(SUBTITLE_TEXT)
        sub_l = max(0, (inner_w - sub_cw) // 2)
        sub_r = max(0, inner_w - sub_l - sub_cw)
        tokens.append(("class:border", "|"))
        tokens.append(("", " " * sub_l))
        tokens.append(("class:subtitle", SUBTITLE_TEXT))
        tokens.append(("", " " * sub_r))
        tokens.append(("class:border", "|\n"))

        tokens.append(("class:border", border_div))
        return tokens

    return Window(content=FormattedTextControl(_render_header), dont_extend_height=True)


def create_framed_footer_window(state: PassBoxState):
    """Zone C: Pinned Persistent Footer Box with Contextual Status."""
    def _render_footer():
        try:
            term_width = get_app().output.get_size().columns
        except Exception:
            term_width = shutil.get_terminal_size(fallback=(80, 24)).columns

        inner_w = max(10, term_width - 2)
        border_top = "+" + ("-" * inner_w) + "+\n"
        border_bot = "+" + ("-" * inner_w) + "+"

        view = state.current_view
        if view == "main":
            s_left = " ● VAULT UNLOCKED (0600) "
            s_right = " [↑/↓] Navigate  •  [Enter] Select  •  [1-5] Jump  •  [q] Exit "
        elif view == "presets":
            s_left = " ● PRESETS MENU "
            s_right = " [↑/↓] Navigate  •  [Enter] Select  •  [1-7] Jump  •  [q] Back "
        elif view == "custom_studio":
            s_left = " ● CUSTOM STUDIO "
            s_right = " [↑/↓] Row  •  [←/→] Adjust  •  [Enter] Roll Key  •  [q] Back "
        elif view == "result":
            s_left = " ● KEY GENERATED "
            s_right = " [Space] Roll  •  [C] Copy  •  [S] Save  •  [q] Back "
        elif view == "vault":
            s_left = " ● VAULT MANAGER "
            s_right = " [↑/↓] Navigate  •  [Enter] Select  •  [1-7] Jump  •  [q] Back "
        elif view == "category":
            s_left = " ● CATEGORY FILTER "
            s_right = " [↑/↓] Navigate  •  [Enter] View  •  [q] Back "
        elif view == "export":
            s_left = " ● EXPORT VAULT "
            s_right = " [↑/↓] Select Format  •  [Enter] Export  •  [q] Back "
        elif view == "settings":
            s_left = " ● SETTINGS & SECURITY "
            s_right = " [↑/↓] Navigate  •  [Enter] Select  •  [1-4] Jump  •  [q] Back "
        else:
            s_left = " ● PASSBOX "
            s_right = " [↑/↓] Navigate  •  [Enter] Select  •  [q] Back "

        tokens = [("class:border", border_top)]

        s_left_cw = get_cwidth(s_left)
        s_right_cw = get_cwidth(s_right)

        if term_width >= 78 and inner_w >= (s_left_cw + s_right_cw + 1):
            gap = max(1, inner_w - s_left_cw - s_right_cw)
            tokens.append(("class:border", "|"))
            tokens.append(("class:status_left", s_left))
            tokens.append(("", " " * gap))
            tokens.append(("class:status_right", s_right))
            tokens.append(("class:border", "|\n"))
        else:
            pad = max(0, (inner_w - s_right_cw) // 2)
            rem = max(0, inner_w - pad - s_right_cw)
            tokens.append(("class:border", "|"))
            tokens.append(("", " " * pad))
            tokens.append(("class:status_right", s_right))
            tokens.append(("", " " * rem))
            tokens.append(("class:border", "|\n"))

        tokens.append(("class:border", border_bot))
        return tokens

    return Window(content=FormattedTextControl(_render_footer), dont_extend_height=True)


def render_list_items(items: List[dict], selected_idx: int, inner_w: int, term_width: int) -> List[Tuple[str, str]]:
    """Helper to render floating card list rows with pixel-perfect get_cwidth right border."""
    tokens = []
    card_w = min(inner_w - 4, 60 if term_width >= 72 else 36)
    menu_l = max(0, (inner_w - card_w) // 2)

    for idx, item in enumerate(items):
        is_sel = (idx == selected_idx)
        tokens.append(("class:border", "|"))
        tokens.append(("", " " * menu_l))

        cursor = "  ▶  " if is_sel else "     "
        icon_str = f"{item.get('icon', '•')}  "
        title_str = item.get("title", "")
        badge_val = item.get("badge", "")

        if term_width >= 72:
            title_field = f"{title_str:<26}"
            badge_field = f" [{badge_val}]" if badge_val else ""
            
            # Measure exact visible width
            row_visible = cursor + icon_str + title_field + badge_field
            row_cw = get_cwidth(row_visible)
            row_r = max(0, inner_w - menu_l - row_cw)

            if is_sel:
                tokens.append(("class:cursor", cursor))
                tokens.append(("class:icon", icon_str))
                tokens.append(("class:selected_title", title_field))
                if badge_field:
                    tokens.append(("class:selected_badge", badge_field))
            else:
                tokens.append(("", cursor))
                tokens.append(("class:icon", icon_str))
                tokens.append(("class:unselected_title", title_field))
                if badge_field:
                    tokens.append(("class:unselected_badge", badge_field))
            tokens.append(("", " " * row_r))
        else:
            title_field = f"{title_str[:22]:<22}"
            row_visible = cursor + icon_str + title_field
            row_cw = get_cwidth(row_visible)
            row_r = max(0, inner_w - menu_l - row_cw)

            if is_sel:
                tokens.append(("class:cursor", cursor))
                tokens.append(("class:icon", icon_str))
                tokens.append(("class:selected_title", title_field))
            else:
                tokens.append(("", cursor))
                tokens.append(("class:icon", icon_str))
                tokens.append(("class:unselected_title", title_field))
            tokens.append(("", " " * row_r))

        tokens.append(("class:border", "|\n"))

        # Spacer row between items
        tokens.append(("class:border", "|"))
        tokens.append(("", " " * inner_w))
        tokens.append(("class:border", "|\n"))

    return tokens



def create_body_window(state: PassBoxState):
    """Zone B: Dynamic State-Driven Interactive Main Body (Zero-Flicker)."""
    def _render_body():
        try:
            term_width = get_app().output.get_size().columns
            term_height = get_app().output.get_size().rows
        except Exception:
            size = shutil.get_terminal_size(fallback=(80, 24))
            term_width, term_height = size.columns, size.lines

        inner_w = max(10, term_width - 2)
        view = state.current_view
        tokens = []

        header_rows = 10 if term_width >= 72 else 5
        footer_rows = 3

        if view == "main":
            items = MAIN_MENU_ITEMS
            sel = state.selected["main"]
            content_rows = len(items) * 2
            body_rows = max(content_rows, term_height - header_rows - footer_rows)
            extra = max(0, body_rows - content_rows)
            pad_top = extra // 2
            pad_bot = extra - pad_top

            for _ in range(pad_top):
                tokens.append(("class:border", "|"))
                tokens.append(("", " " * inner_w))
                tokens.append(("class:border", "|\n"))

            tokens.extend(render_list_items(items, sel, inner_w, term_width))

            for _ in range(pad_bot):
                tokens.append(("class:border", "|"))
                tokens.append(("", " " * inner_w))
                tokens.append(("class:border", "|\n"))

        elif view == "presets":
            items = PRESET_MENU_ITEMS
            sel = state.selected["presets"]
            content_rows = len(items) * 2
            body_rows = max(content_rows, term_height - header_rows - footer_rows)
            extra = max(0, body_rows - content_rows)
            pad_top = extra // 2
            pad_bot = extra - pad_top

            for _ in range(pad_top):
                tokens.append(("class:border", "|"))
                tokens.append(("", " " * inner_w))
                tokens.append(("class:border", "|\n"))

            tokens.extend(render_list_items(items, sel, inner_w, term_width))

            for _ in range(pad_bot):
                tokens.append(("class:border", "|"))
                tokens.append(("", " " * inner_w))
                tokens.append(("class:border", "|\n"))

        elif view == "custom_studio":
            content_rows = 10
            body_rows = max(content_rows, term_height - header_rows - footer_rows)
            extra = max(0, body_rows - content_rows)
            pad_top = extra // 2
            pad_bot = extra - pad_top

            for _ in range(pad_top):
                tokens.append(("class:border", "|"))
                tokens.append(("", " " * inner_w))
                tokens.append(("class:border", "|\n"))

            st_preset = STRENGTH_PRESETS[state.custom_strength_idx]
            cur_len = state.custom_length
            card_w = min(inner_w - 4, 60 if term_width >= 72 else 36)
            pad_l = max(0, (inner_w - card_w) // 2)
            indent = " " * pad_l

            box_top = "┌── CUSTOM PASSWORD STUDIO ───────────────────────────────┐"
            box_mid = f"│  Active Profile: {st_preset['name']:<8} │ Length: {cur_len:>2} chars                  │"
            box_bot = "└─────────────────────────────────────────────────────────┘"

            for box_line in [box_top, box_mid, box_bot]:
                cw = get_cwidth(box_line)
                pad_r = max(0, inner_w - pad_l - cw)
                tokens.append(("class:border", "|"))
                tokens.append(("", indent + box_line + (" " * pad_r)))
                tokens.append(("class:border", "|\n"))

            tokens.append(("class:border", "|"))
            tokens.append(("", " " * inner_w))
            tokens.append(("class:border", "|\n"))

            st_labels = []
            for i, p in enumerate(STRENGTH_PRESETS):
                if i == state.custom_strength_idx:
                    st_labels.append(f"[ ● {p['name']} ]")
                else:
                    st_labels.append(f"[ {p['name']} ]")
            st_dial = " ── ".join(st_labels)

            cursor_0 = " ▶ " if state.selected["custom_row"] == 0 else "   "
            title_0 = "1. 📊 Strength Level : "
            badge_0 = f"◄  {st_dial}  ►" if state.selected["custom_row"] == 0 else f"   {st_dial}   "
            row_0_cw = get_cwidth(cursor_0 + title_0 + badge_0)
            row_0_r = max(0, inner_w - pad_l - row_0_cw)

            tokens.append(("class:border", "|"))
            tokens.append(("", indent))
            if state.selected["custom_row"] == 0:
                tokens.append(("class:cursor", cursor_0))
                tokens.append(("class:selected_title", title_0))
                tokens.append(("class:selected_badge", badge_0))
            else:
                tokens.append(("", cursor_0))
                tokens.append(("class:unselected_title", title_0))
                tokens.append(("class:unselected_badge", badge_0))
            tokens.append(("", " " * row_0_r))
            tokens.append(("class:border", "|\n"))

            slider_len = 20
            pct = (cur_len - 6) / (64 - 6)
            knob_pos = int(pct * (slider_len - 1))
            slider_bar = "─" * knob_pos + "●" + "─" * (slider_len - 1 - knob_pos)

            cursor_1 = " ▶ " if state.selected["custom_row"] == 1 else "   "
            title_1 = "2. 📏 Password Length: "
            badge_1 = f"◄ [ {cur_len:>2} chars ] {slider_bar} ►" if state.selected["custom_row"] == 1 else f"  [ {cur_len:>2} chars ] {slider_bar}  "
            row_1_cw = get_cwidth(cursor_1 + title_1 + badge_1)
            row_1_r = max(0, inner_w - pad_l - row_1_cw)

            tokens.append(("class:border", "|"))
            tokens.append(("", indent))
            if state.selected["custom_row"] == 1:
                tokens.append(("class:cursor", cursor_1))
                tokens.append(("class:selected_title", title_1))
                tokens.append(("class:selected_badge", badge_1))
            else:
                tokens.append(("", cursor_1))
                tokens.append(("class:unselected_title", title_1))
                tokens.append(("class:unselected_badge", badge_1))
            tokens.append(("", " " * row_1_r))
            tokens.append(("class:border", "|\n"))

            cursor_2 = " ▶ " if state.selected["custom_row"] == 2 else "   "
            title_2 = "3. 🎲 Generate Password                "
            badge_2 = "[ Press Enter to Roll ]" if state.selected["custom_row"] == 2 else "[ Ready ]"
            row_2_cw = get_cwidth(cursor_2 + title_2 + badge_2)
            row_2_r = max(0, inner_w - pad_l - row_2_cw)

            tokens.append(("class:border", "|"))
            tokens.append(("", indent))
            if state.selected["custom_row"] == 2:
                tokens.append(("class:cursor", cursor_2))
                tokens.append(("class:selected_title", title_2))
                tokens.append(("class:selected_badge", badge_2))
            else:
                tokens.append(("", cursor_2))
                tokens.append(("class:unselected_title", title_2))
                tokens.append(("class:unselected_badge", badge_2))
            tokens.append(("", " " * row_2_r))
            tokens.append(("class:border", "|\n"))

            cursor_3 = " ▶ " if state.selected["custom_row"] == 3 else "   "
            title_3 = "4. ↩  Back to Presets Menu             "
            badge_3 = "[ Return ]"
            row_3_cw = get_cwidth(cursor_3 + title_3 + badge_3)
            row_3_r = max(0, inner_w - pad_l - row_3_cw)

            tokens.append(("class:border", "|"))
            tokens.append(("", indent))
            if state.selected["custom_row"] == 3:
                tokens.append(("class:cursor", cursor_3))
                tokens.append(("class:selected_title", title_3))
                tokens.append(("class:selected_badge", badge_3))
            else:
                tokens.append(("", cursor_3))
                tokens.append(("class:unselected_title", title_3))
                tokens.append(("class:unselected_badge", badge_3))
            tokens.append(("", " " * row_3_r))
            tokens.append(("class:border", "|\n"))

            for _ in range(pad_bot):
                tokens.append(("class:border", "|"))
                tokens.append(("", " " * inner_w))
                tokens.append(("class:border", "|\n"))

        elif view == "result":
            content_rows = 12
            body_rows = max(content_rows, term_height - header_rows - footer_rows)
            extra = max(0, body_rows - content_rows)
            pad_top = extra // 2
            pad_bot = extra - pad_top

            for _ in range(pad_top):
                tokens.append(("class:border", "|"))
                tokens.append(("", " " * inner_w))
                tokens.append(("class:border", "|\n"))

            pwd = state.generated_password
            box_width = min(inner_w - 4, max(42, get_cwidth(pwd) + 16))
            pad_left = max(0, (inner_w - box_width) // 2)
            pad_right = max(0, inner_w - pad_left - box_width)
            indent = " " * pad_left

            tokens.append(("class:border", "|"))
            tokens.append(("", indent + "┌" + "─" * (box_width - 2) + "┐" + (" " * pad_right)))
            tokens.append(("class:border", "|\n"))

            tokens.append(("class:border", "|"))
            tokens.append(("", indent + "│" + "GENERATED PASSWORD".center(box_width - 2) + "│" + (" " * pad_right)))
            tokens.append(("class:border", "|\n"))

            tokens.append(("class:border", "|"))
            tokens.append(("", indent + "│" + " " * (box_width - 2) + "│" + (" " * pad_right)))
            tokens.append(("class:border", "|\n"))

            pwd_centered = pwd.center(box_width - 2)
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

            score = state.strength_info.get("score", 0)
            rating = state.strength_info.get("rating", "STRONG")
            bar_len = 16
            filled = int((score / 100) * bar_len)
            meter = "█" * filled + "░" * (bar_len - filled)

            info_line = f"Strength: [{meter}] {score}/100 · {rating}"
            info_cw = get_cwidth(info_line)
            info_pad = max(0, (inner_w - info_cw) // 2)
            info_rem = max(0, inner_w - info_pad - info_cw)
            tokens.append(("class:border", "|"))
            tokens.append(("", (" " * info_pad)))
            tokens.append(("class:selected_badge", info_line))
            tokens.append(("", (" " * info_rem)))
            tokens.append(("class:border", "|\n"))

            tokens.append(("class:border", "|"))
            if state.flash_message:
                flash_cw = get_cwidth(state.flash_message)
                flash_pad = max(0, (inner_w - flash_cw) // 2)
                flash_rem = max(0, inner_w - flash_pad - flash_cw)
                tokens.append(("", (" " * flash_pad)))
                tokens.append(("class:selected_badge", f"{state.flash_message}"))
                tokens.append(("", (" " * flash_rem)))
            else:
                tokens.append(("", " " * inner_w))
            tokens.append(("class:border", "|\n"))

            act_w = min(inner_w - 4, 46)
            act_l = max(0, (inner_w - act_w) // 2)

            for idx, item in enumerate(RESULT_ACTION_ITEMS):
                is_sel = (idx == state.selected["result"])
                cursor = "  ▶  " if is_sel else "     "
                icon_str = f"{item['icon']}  "
                title_str = f"{item['title']:<26}"
                row_visible = cursor + icon_str + title_str
                row_cw = get_cwidth(row_visible)
                row_r = max(0, inner_w - act_l - row_cw)

                tokens.append(("class:border", "|"))
                tokens.append(("", " " * act_l))
                if is_sel:
                    tokens.append(("class:cursor", cursor))
                    tokens.append(("class:icon", icon_str))
                    tokens.append(("class:selected_title", title_str))
                else:
                    tokens.append(("", cursor))
                    tokens.append(("class:icon", icon_str))
                    tokens.append(("class:unselected_title", title_str))
                tokens.append(("", " " * row_r))
                tokens.append(("class:border", "|\n"))


            for _ in range(pad_bot):
                tokens.append(("class:border", "|"))
                tokens.append(("", " " * inner_w))
                tokens.append(("class:border", "|\n"))

        elif view == "vault":
            items = VAULT_MENU_ITEMS
            sel = state.selected["vault"]
            content_rows = len(items) * 2
            body_rows = max(content_rows, term_height - header_rows - footer_rows)
            extra = max(0, body_rows - content_rows)
            pad_top = extra // 2
            pad_bot = extra - pad_top

            for _ in range(pad_top):
                tokens.append(("class:border", "|"))
                tokens.append(("", " " * inner_w))
                tokens.append(("class:border", "|\n"))

            tokens.extend(render_list_items(items, sel, inner_w, term_width))

            for _ in range(pad_bot):
                tokens.append(("class:border", "|"))
                tokens.append(("", " " * inner_w))
                tokens.append(("class:border", "|\n"))

        elif view == "settings":
            items = SETTINGS_MENU_ITEMS
            sel = state.selected["settings"]
            content_rows = len(items) * 2
            body_rows = max(content_rows, term_height - header_rows - footer_rows)
            extra = max(0, body_rows - content_rows)
            pad_top = extra // 2
            pad_bot = extra - pad_top

            for _ in range(pad_top):
                tokens.append(("class:border", "|"))
                tokens.append(("", " " * inner_w))
                tokens.append(("class:border", "|\n"))

            tokens.extend(render_list_items(items, sel, inner_w, term_width))

            for _ in range(pad_bot):
                tokens.append(("class:border", "|"))
                tokens.append(("", " " * inner_w))
                tokens.append(("class:border", "|\n"))

        elif view == "export":
            items = EXPORT_MENU_ITEMS
            sel = state.selected["export"]
            content_rows = len(items) * 2
            body_rows = max(content_rows, term_height - header_rows - footer_rows)
            extra = max(0, body_rows - content_rows)
            pad_top = extra // 2
            pad_bot = extra - pad_top

            for _ in range(pad_top):
                tokens.append(("class:border", "|"))
                tokens.append(("", " " * inner_w))
                tokens.append(("class:border", "|\n"))

            tokens.extend(render_list_items(items, sel, inner_w, term_width))

            for _ in range(pad_bot):
                tokens.append(("class:border", "|"))
                tokens.append(("", " " * inner_w))
                tokens.append(("class:border", "|\n"))

        elif view == "category":
            items = state.active_category_items
            sel = state.selected["category"]
            content_rows = len(items) * 2
            body_rows = max(content_rows, term_height - header_rows - footer_rows)
            extra = max(0, body_rows - content_rows)
            pad_top = extra // 2
            pad_bot = extra - pad_top

            for _ in range(pad_top):
                tokens.append(("class:border", "|"))
                tokens.append(("", " " * inner_w))
                tokens.append(("class:border", "|\n"))

            tokens.extend(render_list_items(items, sel, inner_w, term_width))

            for _ in range(pad_bot):
                tokens.append(("class:border", "|"))
                tokens.append(("", " " * inner_w))
                tokens.append(("class:border", "|\n"))

        return tokens

    return Window(content=FormattedTextControl(_render_body))


def run_passbox_state_machine(output: Optional[Any] = None) -> Optional[Tuple[str, Any]]:
    """
    Run the unified single-session state machine without flickering.
    """
    state = PassBoxState()

    def _roll_pwd(params: Dict[str, Any]):
        state.last_gen_params = params
        state.generated_password = generate_password(
            length=int(params["length"]),
            include_lowercase=bool(params.get("include_lowercase", True)),
            include_uppercase=bool(params.get("include_uppercase", True)),
            include_numbers=bool(params.get("include_numbers", True)),
            include_symbols=bool(params.get("include_symbols", True)),
            symbols_set=params.get("symbols_set"),
        )
        state.strength_info = evaluate_password_strength(state.generated_password)
        state.flash_message = ""
        state.selected["result"] = 0

    kb = KeyBindings()

    @kb.add("up")
    @kb.add("k")
    def _on_up(event):
        view = state.current_view
        if view in ["main", "presets", "vault", "settings", "export", "category"]:
            items_len = len(MAIN_MENU_ITEMS) if view == "main" else (
                len(PRESET_MENU_ITEMS) if view == "presets" else (
                    len(VAULT_MENU_ITEMS) if view == "vault" else (
                        len(SETTINGS_MENU_ITEMS) if view == "settings" else (
                            len(EXPORT_MENU_ITEMS) if view == "export" else len(state.active_category_items)
                        )
                    )
                )
            )
            state.selected[view] = (state.selected[view] - 1) % items_len
        elif view == "custom_studio":
            state.selected["custom_row"] = (state.selected["custom_row"] - 1) % 4
        elif view == "result":
            state.selected["result"] = (state.selected["result"] - 1) % len(RESULT_ACTION_ITEMS)

    @kb.add("down")
    @kb.add("j")
    def _on_down(event):
        view = state.current_view
        if view in ["main", "presets", "vault", "settings", "export", "category"]:
            items_len = len(MAIN_MENU_ITEMS) if view == "main" else (
                len(PRESET_MENU_ITEMS) if view == "presets" else (
                    len(VAULT_MENU_ITEMS) if view == "vault" else (
                        len(SETTINGS_MENU_ITEMS) if view == "settings" else (
                            len(EXPORT_MENU_ITEMS) if view == "export" else len(state.active_category_items)
                        )
                    )
                )
            )
            state.selected[view] = (state.selected[view] + 1) % items_len
        elif view == "custom_studio":
            state.selected["custom_row"] = (state.selected["custom_row"] + 1) % 4
        elif view == "result":
            state.selected["result"] = (state.selected["result"] + 1) % len(RESULT_ACTION_ITEMS)

    @kb.add("left")
    @kb.add("h")
    @kb.add("-")
    def _on_left(event):
        if state.current_view == "custom_studio":
            if state.selected["custom_row"] == 0:
                state.custom_strength_idx = max(0, state.custom_strength_idx - 1)
            elif state.selected["custom_row"] == 1:
                state.custom_length = max(6, state.custom_length - 1)

    @kb.add("right")
    @kb.add("l")
    @kb.add("+")
    @kb.add("=")
    def _on_right(event):
        if state.current_view == "custom_studio":
            if state.selected["custom_row"] == 0:
                state.custom_strength_idx = min(len(STRENGTH_PRESETS) - 1, state.custom_strength_idx + 1)
            elif state.selected["custom_row"] == 1:
                state.custom_length = min(64, state.custom_length + 1)

    @kb.add("enter")
    def _on_enter(event):
        view = state.current_view
        if view == "main":
            key = MAIN_MENU_ITEMS[state.selected["main"]]["key"]
            if key == "generate":
                state.push_view("presets")
            elif key == "strength":
                state.exit_action = ("check_strength", None)
                event.app.exit(result=state.exit_action)
            elif key == "vault":
                state.push_view("vault")
            elif key == "settings":
                state.push_view("settings")
            elif key == "exit":
                state.exit_action = ("exit", None)
                event.app.exit(result=state.exit_action)

        elif view == "presets":
            key = PRESET_MENU_ITEMS[state.selected["presets"]]["key"]
            if key == "custom":
                state.push_view("custom_studio")
            elif key == "back":
                state.pop_view()
            elif key == "pin":
                _roll_pwd({
                    "length": 4,
                    "include_lowercase": False,
                    "include_uppercase": False,
                    "include_numbers": True,
                    "include_symbols": False,
                    "symbols_set": None,
                })
                state.push_view("result")
            elif key in ["social", "banking", "work", "device"]:
                preset_map = {
                    "social": ("🌐 Social Media", STANDARD_SYMBOLS),
                    "banking": ("🏦 Banking & Financial", BANK_SAFE_SYMBOLS),
                    "work": ("📧 Work & Email", SYMBOL_CHARS),
                    "device": ("💻 Device", None),
                }
                name, sym = preset_map[key]
                target = PRESETS[name]
                _roll_pwd({
                    "length": int(target["length"]),
                    "include_lowercase": bool(target["include_lowercase"]),
                    "include_uppercase": bool(target["include_uppercase"]),
                    "include_numbers": bool(target["include_numbers"]),
                    "include_symbols": bool(target["include_symbols"]),
                    "symbols_set": sym,
                })
                state.push_view("result")

        elif view == "custom_studio":
            row = state.selected["custom_row"]
            if row == 2:
                p = STRENGTH_PRESETS[state.custom_strength_idx]
                _roll_pwd({
                    "length": state.custom_length,
                    "include_lowercase": p["include_lowercase"],
                    "include_uppercase": p["include_uppercase"],
                    "include_numbers": p["include_numbers"],
                    "include_symbols": p["include_symbols"],
                    "symbols_set": None,
                })
                state.push_view("result")
            elif row == 3:
                state.pop_view()
            elif row == 0:
                state.selected["custom_row"] = 1
            elif row == 1:
                state.selected["custom_row"] = 2

        elif view == "result":
            act = RESULT_ACTION_ITEMS[state.selected["result"]]["key"]
            if act == "copy":
                _, msg = copy_to_clipboard(state.generated_password)
                state.flash_message = f"✓ {msg}"
            elif act == "regenerate":
                _roll_pwd(state.last_gen_params)
            elif act == "save":
                state.exit_action = ("save_carried", state.generated_password)
                event.app.exit(result=state.exit_action)
            elif act == "back":
                state.pop_view()

        elif view == "vault":
            key = VAULT_MENU_ITEMS[state.selected["vault"]]["key"]
            if key == "add":
                state.exit_action = ("add_credential", None)
                event.app.exit(result=state.exit_action)
            elif key == "search":
                state.exit_action = ("search_vault", None)
                event.app.exit(result=state.exit_action)
            elif key == "audit":
                state.exit_action = ("audit_vault", None)
                event.app.exit(result=state.exit_action)
            elif key == "category":
                # Build category list
                all_creds = excel_storage.get_all_credentials(mask_passwords=True)
                categories = sorted(list({c.get("category", "NONE") for c in all_creds if c.get("category")}))
                if not categories:
                    categories = ["NONE"]
                cat_items = []
                for idx, cat in enumerate(categories):
                    count = sum(1 for c in all_creds if c.get("category", "NONE") == cat)
                    cat_items.append({"key": cat, "num": str(idx + 1), "icon": "📁", "title": cat, "badge": f"{count} Logins"})
                cat_items.append({"key": "back", "num": str(len(cat_items) + 1), "icon": "↩", "title": "Back to Vault Menu", "badge": "Return"})
                state.active_category_items = cat_items
                state.selected["category"] = 0
                state.push_view("category")
            elif key == "export":
                state.push_view("export")
            elif key == "import":
                state.exit_action = ("import_vault", None)
                event.app.exit(result=state.exit_action)
            elif key == "back":
                state.pop_view()

        elif view == "settings":
            key = SETTINGS_MENU_ITEMS[state.selected["settings"]]["key"]
            if key == "password":
                state.exit_action = ("change_password", None)
                event.app.exit(result=state.exit_action)
            elif key == "export":
                state.push_view("export")
            elif key == "import":
                state.exit_action = ("import_vault", None)
                event.app.exit(result=state.exit_action)
            elif key == "back":
                state.pop_view()

        elif view == "export":
            key = EXPORT_MENU_ITEMS[state.selected["export"]]["key"]
            if key == "back":
                state.pop_view()
            else:
                state.exit_action = (f"export_{key}", None)
                event.app.exit(result=state.exit_action)

        elif view == "category":
            item = state.active_category_items[state.selected["category"]]
            if item["key"] == "back":
                state.pop_view()
            else:
                state.exit_action = ("filter_category_view", item["key"])
                event.app.exit(result=state.exit_action)

    @kb.add("space")
    def _on_space(event):
        if state.current_view == "result":
            _roll_pwd(state.last_gen_params)

    @kb.add("c")
    def _on_c(event):
        if state.current_view == "result":
            _, msg = copy_to_clipboard(state.generated_password)
            state.flash_message = f"✓ {msg}"

    @kb.add("s")
    def _on_s(event):
        if state.current_view == "result":
            state.exit_action = ("save_carried", state.generated_password)
            event.app.exit(result=state.exit_action)

    @kb.add("q")
    @kb.add("escape")
    @kb.add("c-c")
    def _on_quit(event):
        if len(state.view_stack) > 1:
            state.pop_view()
        else:
            state.exit_action = ("exit", None)
            event.app.exit(result=state.exit_action)

    for i in range(1, 8):
        def _make_jump(num=i):
            def _jump(event):
                view = state.current_view
                if view in ["main", "presets", "vault", "settings", "export", "category"]:
                    items_len = len(MAIN_MENU_ITEMS) if view == "main" else (
                        len(PRESET_MENU_ITEMS) if view == "presets" else (
                            len(VAULT_MENU_ITEMS) if view == "vault" else (
                                len(SETTINGS_MENU_ITEMS) if view == "settings" else (
                                    len(EXPORT_MENU_ITEMS) if view == "export" else len(state.active_category_items)
                                )
                            )
                        )
                    )
                    idx = num - 1
                    if idx < items_len:
                        state.selected[view] = idx
                        _on_enter(event)
            return _jump
        kb.add(str(i))(_make_jump(i))

    header_window = create_framed_header_window()
    body_window = create_body_window(state)
    footer_window = create_framed_footer_window(state)

    root_container = HSplit([
        header_window,
        body_window,
        footer_window,
    ])

    if output is None:
        try:
            from prompt_toolkit.output.defaults import create_output
            output = create_output(always_prefer_tty=True)
        except Exception:
            from prompt_toolkit.output import DummyOutput
            output = DummyOutput()

    app = Application(
        layout=Layout(root_container),
        key_bindings=kb,
        style=APP_STYLE,
        full_screen=True,
        mouse_support=False,
        output=output,
    )

    return app.run()


def create_passbox_app(
    body_content: Optional[Any] = None,
    custom_key_bindings: Optional[KeyBindings] = None,
    full_screen: bool = True,
    output: Optional[Any] = None,
    status_left: Optional[str] = None,
    hotkey_text: Optional[str] = None,
) -> Application:
    """Legacy helper for single floating card prompts."""
    state = PassBoxState()
    header_window = create_framed_header_window()

    if body_content is None:
        body_control = FormattedTextControl([("", "\n"), ("class:hotkey", "  Use Arrow keys to navigate. Press [q] to exit.\n")])
    elif isinstance(body_content, FormattedTextControl):
        body_control = body_content
    else:
        body_control = FormattedTextControl(body_content)

    body_window = Window(content=body_control)
    footer_window = create_framed_footer_window(state)

    root_container = HSplit([
        header_window,
        body_window,
        footer_window,
    ])

    layout = Layout(root_container)
    kb = custom_key_bindings or KeyBindings()

    if output is None:
        try:
            from prompt_toolkit.output.defaults import create_output
            output = create_output(always_prefer_tty=True)
        except Exception:
            from prompt_toolkit.output import DummyOutput
            output = DummyOutput()

    return Application(
        layout=layout,
        key_bindings=kb,
        style=APP_STYLE,
        full_screen=full_screen,
        mouse_support=False,
        output=output,
    )


def select_floating_card_menu(
    menu_items: List[dict],
    status_left: Optional[str] = None,
    hotkey_text: Optional[str] = None,
    output: Optional[Any] = None,
) -> Optional[str]:
    """Single menu selector with Yellow Classic ASCII Borders."""
    selected_idx = [0]

    def get_menu_formatted_text():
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
        content_rows = len(menu_items) * 2

        available_body_rows = max(content_rows, term_height - header_rows - footer_rows)
        extra_rows = max(0, available_body_rows - content_rows)
        pad_top = extra_rows // 2
        pad_bottom = extra_rows - pad_top

        for _ in range(pad_top):
            tokens.append(("class:border", "|"))
            tokens.append(("", " " * inner_w))
            tokens.append(("class:border", "|\n"))

        tokens.extend(render_list_items(menu_items, selected_idx[0], inner_w, term_width))

        for _ in range(pad_bottom):
            tokens.append(("class:border", "|"))
            tokens.append(("", " " * inner_w))
            tokens.append(("class:border", "|\n"))

        return tokens

    kb = KeyBindings()

    @kb.add("up")
    @kb.add("k")
    def _up(event):
        selected_idx[0] = (selected_idx[0] - 1) % len(menu_items)

    @kb.add("down")
    @kb.add("j")
    def _down(event):
        selected_idx[0] = (selected_idx[0] + 1) % len(menu_items)

    @kb.add("enter")
    def _enter(event):
        event.app.exit(result=menu_items[selected_idx[0]]["key"])

    @kb.add("q")
    @kb.add("c-c")
    @kb.add("escape")
    def _quit(event):
        event.app.exit(result="back")

    for i in range(len(menu_items)):
        def _make_jump(num=i):
            def _jump(event):
                event.app.exit(result=menu_items[num]["key"])
            return _jump
        kb.add(str(i + 1))(_make_jump(i))

    menu_control = FormattedTextControl(get_menu_formatted_text)
    app = create_passbox_app(
        body_content=menu_control,
        custom_key_bindings=kb,
        full_screen=True,
        output=output,
        status_left=status_left or " ● PASSBOX ",
        hotkey_text=hotkey_text or " [↑/↓] Navigate  •  [Enter] Select  •  [q] Back ",
    )

    return app.run()


def select_main_menu(output: Optional[Any] = None) -> Optional[str]:
    """Render Main Menu."""
    return select_floating_card_menu(
        menu_items=MAIN_MENU_ITEMS,
        status_left=" ● VAULT UNLOCKED (0600) ",
        hotkey_text=" [↑/↓] Navigate  •  [Enter] Select  •  [1-5] Jump  •  [q] Exit ",
        output=output,
    )


def select_vault_menu(output: Optional[Any] = None) -> Optional[str]:
    """Render Vault Manager Menu."""
    return select_floating_card_menu(
        menu_items=VAULT_MENU_ITEMS,
        status_left=" ● VAULT MANAGER ",
        hotkey_text=" [↑/↓] Navigate  •  [Enter] Select  •  [1-7] Jump  •  [q] Back ",
        output=output,
    )


def select_settings_menu(output: Optional[Any] = None) -> Optional[str]:
    """Render Settings Menu."""
    return select_floating_card_menu(
        menu_items=SETTINGS_MENU_ITEMS,
        status_left=" ● SETTINGS & SECURITY ",
        hotkey_text=" [↑/↓] Navigate  •  [Enter] Select  •  [1-4] Jump  •  [q] Back ",
        output=output,
    )


def show_notice_modal_screen(
    title: str,
    message_lines: List[str],
    status_left: str = " ● NOTICE ",
    hotkey_text: str = " [Enter] Continue  •  [q] Return ",
    output: Optional[Any] = None,
) -> None:
    """
    Render any notice, success, or confirmation card inside the full-screen Yellow ASCII Framed Container.
    """
    def get_modal_formatted_text():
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
        content_rows = len(message_lines) + 4

        available_body_rows = max(content_rows, term_height - header_rows - footer_rows)
        extra_rows = max(0, available_body_rows - content_rows)
        pad_top = extra_rows // 2
        pad_bottom = extra_rows - pad_top

        for _ in range(pad_top):
            tokens.append(("class:border", "|"))
            tokens.append(("", " " * inner_w))
            tokens.append(("class:border", "|\n"))

        max_line_cw = max((get_cwidth(l) for l in message_lines), default=40)
        card_w = min(inner_w - 4, max(52, max_line_cw + 6))
        pad_l = max(0, (inner_w - card_w) // 2)
        indent = " " * pad_l

        title_cw = get_cwidth(title)
        dash_len = max(0, card_w - title_cw - 5)
        box_top = "┌── " + title + " " + ("─" * dash_len) + "┐"
        cw_top = get_cwidth(box_top)
        tokens.append(("class:border", "|"))
        tokens.append(("", indent + box_top + (" " * max(0, inner_w - pad_l - cw_top))))
        tokens.append(("class:border", "|\n"))

        for l in message_lines:
            l_cw = get_cwidth(l)
            rem_space = max(0, card_w - 4 - l_cw)
            line_str = "│ " + l + (" " * rem_space) + " │"
            cw_l = get_cwidth(line_str)
            tokens.append(("class:border", "|"))
            tokens.append(("", indent + line_str + (" " * max(0, inner_w - pad_l - cw_l))))
            tokens.append(("class:border", "|\n"))

        box_bot = "└" + ("─" * (card_w - 2)) + "┘"
        cw_bot = get_cwidth(box_bot)
        tokens.append(("class:border", "|"))
        tokens.append(("", indent + box_bot + (" " * max(0, inner_w - pad_l - cw_bot))))
        tokens.append(("class:border", "|\n"))

        for _ in range(pad_bottom):
            tokens.append(("class:border", "|"))
            tokens.append(("", " " * inner_w))
            tokens.append(("class:border", "|\n"))

        return tokens

    kb = KeyBindings()
    @kb.add("enter")
    @kb.add("space")
    @kb.add("q")
    @kb.add("escape")
    def _exit_modal(event):
        event.app.exit()

    menu_control = FormattedTextControl(get_modal_formatted_text)
    app = create_passbox_app(
        body_content=menu_control,
        custom_key_bindings=kb,
        full_screen=True,
        output=output,
        status_left=status_left,
        hotkey_text=hotkey_text,
    )
    app.run()

