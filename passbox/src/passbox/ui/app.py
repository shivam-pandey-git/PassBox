"""
PassBox Interactive Terminal Application (`passbox.ui.app`).

Runs a Single Long-Lived prompt_toolkit Application session with Zero-Flicker State Routing:
  - Zone A: Responsive Header Box (+------------------+) [PERSISTENT]
  - Zone B: Dynamic Interactive Body Box (+------------------+) [STATE-DRIVEN SWAP]
  - Zone C: Pinned Persistent Footer Box (+------------------+) [PERSISTENT & CONTEXTUAL]
"""

from typing import Any, Dict, List, Optional, Tuple
from prompt_toolkit.application import Application
from prompt_toolkit.application.current import get_app
from prompt_toolkit.key_binding import KeyBindings
from prompt_toolkit.layout import HSplit, Layout, Window
from prompt_toolkit.layout.controls import FormattedTextControl
from prompt_toolkit.styles import Style
from prompt_toolkit.utils import get_cwidth

from passbox import excel_storage
from passbox.clipboard import copy_to_clipboard
from passbox.generator import (
    BANK_SAFE_SYMBOLS,
    PRESETS,
    STANDARD_SYMBOLS,
    SYMBOL_CHARS,
    generate_password,
)
from passbox.strength import evaluate_password_strength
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
from passbox.ui.theme import BITROSTER, MICRO_BLOCK_LOGO, SUBTITLE_TEXT

APP_STYLE = Style.from_dict({
    "": "bg:#f4f6fb #1f2937",
    "border": "bg:#f4f6fb #2563eb bold",
    "header": "bg:#f4f6fb #0f766e bold",
    "logo_top": "bg:#f4f6fb #475569 bold",
    "logo_bottom": "bg:#f4f6fb #2563eb bold",
    "subtitle": "bg:#f4f6fb #64748b",
    "cursor": "bg:#f4f6fb #2563eb bold",
    "icon": "bg:#f4f6fb #1e293b",
    "selected_bar": "bg:#bfdbfe fg:#0f172a bold",
    "selected_bar_badge": "bg:#bfdbfe fg:#1d4ed8 bold",
    "selected_title": "bg:#f4f6fb #0f172a bold",
    "selected_badge": "bg:#f4f6fb #0369a1 bold",
    "unselected_title": "bg:#f4f6fb #334155",
    "unselected_badge": "bg:#f4f6fb #64748b",
    "status_left": "bg:#f4f6fb #15803d bold",
    "status_right": "bg:#f4f6fb #334155",
    "hotkey": "bg:#f4f6fb #2563eb bold",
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
    {"name": "High", "desc": "Letters + Numbers + Symbols (All Sets)", "include_lowercase": True, "include_uppercase": True, "include_numbers": True, "include_symbols": True},
    {"name": "Medium", "desc": "Letters + Numbers (a-z, A-Z, 0-9)", "include_lowercase": True, "include_uppercase": True, "include_numbers": True, "include_symbols": False},
    {"name": "Low", "desc": "Letters only (a-z, A-Z)", "include_lowercase": True, "include_uppercase": True, "include_numbers": False, "include_symbols": False},
]

RESULT_ACTION_ITEMS = [
    {"key": "copy", "icon": "📋", "title": "Copy to Clipboard", "badge": "Instant Copy"},
    {"key": "regenerate", "icon": "🔄", "title": "Generate Again", "badge": "Re-Roll"},
    {"key": "save", "icon": "💾", "title": "Save to Vault", "badge": "Save Entry"},
    {"key": "back", "icon": "↩", "title": "Back to Generator", "badge": "Return"},
]

LIST_VIEW_CONFIG: Dict[str, Tuple[Optional[List[dict]], str]] = {
    "main": (MAIN_MENU_ITEMS, "MAIN DASHBOARD"),
    "presets": (PRESET_MENU_ITEMS, "PASSWORD PRESETS & PROFILES"),
    "vault": (VAULT_MENU_ITEMS, "PASSBOX VAULT MANAGER"),
    "settings": (SETTINGS_MENU_ITEMS, "SYSTEM SETTINGS & SECURITY"),
    "export": (EXPORT_MENU_ITEMS, "EXPORT VAULT BACKUP"),
    "category": (None, "FILTER VAULT BY CATEGORY"),
}

FOOTER_CONTEXT: Dict[str, Tuple[str, str]] = {
    "main": (" ● VAULT UNLOCKED (0600) ", " [↑/↓] Navigate  •  [Enter] Select  •  [1-5] Jump  •  [q] Exit "),
    "presets": (" ● PRESETS MENU ", " [↑/↓] Navigate  •  [Enter] Select  •  [1-7] Jump  •  [q] Back "),
    "custom_studio": (" ● CUSTOM STUDIO ", " [↑/↓] Row  •  [←/→] Adjust  •  [Enter] Roll Key  •  [q] Back "),
    "result": (" ● KEY GENERATED ", " [Space] Roll  •  [C] Copy  •  [S] Save  •  [q] Back "),
    "vault": (" ● VAULT MANAGER ", " [↑/↓] Navigate  •  [Enter] Select  •  [1-7] Jump  •  [q] Back "),
    "category": (" ● CATEGORY FILTER ", " [↑/↓] Navigate  •  [Enter] View  •  [q] Back "),
    "export": (" ● EXPORT VAULT ", " [↑/↓] Select Format  •  [Enter] Export  •  [q] Back "),
    "settings": (" ● SETTINGS & SECURITY ", " [↑/↓] Navigate  •  [Enter] Select  •  [1-4] Jump  •  [q] Back "),
}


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
        self.custom_strength_idx: int = 0  # High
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


def _get_list_items(state: PassBoxState, view: str) -> List[dict]:
    items, _ = LIST_VIEW_CONFIG[view]
    return state.active_category_items if items is None else items


def create_framed_header_window():
    """Zone A: Responsive Header Box with PassBox ASCII/Braille Borders."""

    def _render_header():
        term_width, _ = get_terminal_dimensions(get_app)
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


def create_framed_footer_window(
    state: PassBoxState,
    status_left: Optional[str] = None,
    hotkey_text: Optional[str] = None,
):
    """Zone C: Pinned Persistent Footer Box with Contextual Status."""

    def _render_footer():
        term_width, _ = get_terminal_dimensions(get_app)
        inner_w = max(10, term_width - 2)
        border_top = "+" + ("-" * inner_w) + "+\n"
        border_bot = "+" + ("-" * inner_w) + "+"

        default_left, default_right = FOOTER_CONTEXT.get(
            state.current_view,
            (" ● PASSBOX ", " [↑/↓] Navigate  •  [Enter] Select  •  [q] Back "),
        )
        s_left = status_left if status_left is not None else default_left
        s_right = hotkey_text if hotkey_text is not None else default_right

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
            disp_right = s_right
            if s_right_cw > inner_w:
                while disp_right and get_cwidth(disp_right) > inner_w:
                    disp_right = disp_right[:-1]
            disp_cw = get_cwidth(disp_right)
            pad = max(0, (inner_w - disp_cw) // 2)
            rem = max(0, inner_w - pad - disp_cw)
            tokens.append(("class:border", "|"))
            tokens.append(("", " " * pad))
            tokens.append(("class:status_right", disp_right))
            tokens.append(("", " " * rem))
            tokens.append(("class:border", "|\n"))

        tokens.append(("class:border", border_bot))
        return tokens

    return Window(content=FormattedTextControl(_render_footer), dont_extend_height=True)


def render_list_items(
    items: List[dict],
    selected_idx: int,
    inner_w: int,
    term_width: int,
    menu_title: str = "MENU",
) -> List[Tuple[str, str]]:
    """Render floating card list rows within a unified framed container."""
    tokens: List[Tuple[str, str]] = []
    card_w, pad_l, indent, box_inner_w = compute_card_geometry(
        inner_w, max_w=108, ratio=0.84
    )
    top_bar, _, bot_bar, empty_row = card_chrome_lines(menu_title, box_inner_w)

    append_card_chrome(tokens, top_bar, inner_w, pad_l, indent)
    append_card_chrome(tokens, empty_row, inner_w, pad_l, indent)

    for idx, item in enumerate(items):
        is_sel = idx == selected_idx
        cursor = " ▶ " if is_sel else "   "
        icon_str = f"{item.get('icon', '•')} "
        badge_val = item.get("badge", "")
        badge_str = f"[{badge_val}]" if badge_val else ""
        append_card_row(
            tokens,
            f"{cursor}{idx + 1}. {icon_str}{item.get('title', '')}",
            badge_str,
            card_w,
            box_inner_w,
            inner_w,
            pad_l,
            indent,
            "class:selected_bar" if is_sel else "class:unselected_title",
        )

    append_card_chrome(tokens, empty_row, inner_w, pad_l, indent)
    append_card_chrome(tokens, bot_bar, inner_w, pad_l, indent)
    return tokens


def create_body_window(state: PassBoxState):
    """Zone B: Dynamic State-Driven Interactive Main Body (Zero-Flicker)."""

    def _render_body():
        term_width, term_height = get_terminal_dimensions(get_app)
        view = state.current_view
        tokens: List[Tuple[str, str]] = []

        if view in LIST_VIEW_CONFIG:
            items = _get_list_items(state, view)
            _, menu_title = LIST_VIEW_CONFIG[view]
            sel = state.selected[view]
            inner_w, pad_top, pad_bot = compute_body_padding(
                term_width, term_height, len(items) + 4
            )
            append_blank_frame_rows(tokens, pad_top, inner_w)
            tokens.extend(render_list_items(items, sel, inner_w, term_width, menu_title=menu_title))
            append_blank_frame_rows(tokens, pad_bot, inner_w)
            return tokens

        if view == "custom_studio":
            inner_w, pad_top, pad_bot = compute_body_padding(term_width, term_height, 11)
            append_blank_frame_rows(tokens, pad_top, inner_w)

            st_preset = STRENGTH_PRESETS[state.custom_strength_idx]
            cur_len = state.custom_length
            card_w, pad_l, indent, box_inner_w = compute_card_geometry(
                inner_w, max_w=108, ratio=0.84
            )
            top_bar, div_line, bot_line, _ = card_chrome_lines(
                "CUSTOM PASSWORD STUDIO", box_inner_w
            )
            p_name = st_preset["name"]
            sub_line = (
                "│"
                + make_box_row(
                    f"  Selected Difficulty: [ {p_name} ]",
                    f"Selected Length: [ {cur_len:>2} chars ]  ",
                    box_inner_w,
                )
                + "│"
            )

            for line_str in (top_bar, sub_line, div_line):
                append_card_chrome(tokens, line_str, inner_w, pad_l, indent)

            sel_row = state.selected["custom_row"]
            total_presets = len(STRENGTH_PRESETS)
            if box_inner_w >= 88:
                track_w = max(2, min(10, (box_inner_w - 74) // 2))
                conn = "─" * track_w
                p0 = "⬤ High" if state.custom_strength_idx == 0 else "◯ High"
                p1 = "⬤ Medium" if state.custom_strength_idx == 1 else "◯ Medium"
                p2 = "⬤ Low" if state.custom_strength_idx == 2 else "◯ Low"
                slider_str = f"{p0} {conn} {p1} {conn} {p2}"
                badge_0 = f"◄ [ {p_name:^6} ] ──{slider_str}── ►" if sel_row == 0 else f"  [ {p_name:^6} ] ──{slider_str}──  "
            elif box_inner_w >= 62:
                p0 = "⬤ High" if state.custom_strength_idx == 0 else "◯ High"
                p1 = "⬤ Med" if state.custom_strength_idx == 1 else "◯ Med"
                p2 = "⬤ Low" if state.custom_strength_idx == 2 else "◯ Low"
                slider_str = f"{p0} ── {p1} ── {p2}"
                badge_0 = f"◄ [ {p_name} ] ─{slider_str}─ ►" if sel_row == 0 else f"  [ {p_name} ] ─{slider_str}─  "
            else:
                badge_0 = (
                    f"◄ [ ⬤ {p_name} ] ({state.custom_strength_idx+1}/{total_presets}) ►"
                    if sel_row == 0
                    else f"  [ {p_name} ] ({state.custom_strength_idx+1}/{total_presets})  "
                )

            avail_slider = max(8, min(48, box_inner_w - 46))
            pct = (cur_len - 6) / (64 - 6)
            knob_pos = int(pct * (avail_slider - 1))
            slider_bar = "─" * knob_pos + "⬤" + "─" * (avail_slider - 1 - knob_pos)
            badge_1 = (
                f"◄ [ {cur_len:>2} chars ] {slider_bar} ►"
                if sel_row == 1
                else f"  [ {cur_len:>2} chars ] {slider_bar}  "
            )

            studio_rows = [
                (0, "1. 📊 Difficulty Level  :", badge_0),
                (1, "2. 📏 Password Length   :", badge_1),
                (2, "3. 🎲 Generate Password", "[ Press Enter to Roll ]" if sel_row == 2 else "[ Ready ]"),
                (3, "4. ↩  Back to Presets Menu", "[ Return ]"),
            ]

            for r_idx, t_str, b_str in studio_rows:
                is_sel = r_idx == sel_row
                cursor = " ▶ " if is_sel else "   "
                append_card_row(
                    tokens,
                    cursor + t_str,
                    b_str,
                    card_w,
                    box_inner_w,
                    inner_w,
                    pad_l,
                    indent,
                    "class:selected_bar" if is_sel else "class:unselected_title",
                )

            append_card_chrome(tokens, bot_line, inner_w, pad_l, indent)
            append_blank_frame_rows(tokens, pad_bot, inner_w)
            return tokens

        if view == "result":
            inner_w, pad_top, pad_bot = compute_body_padding(term_width, term_height, 15)
            append_blank_frame_rows(tokens, pad_top, inner_w)

            pwd = state.generated_password
            card_w, pad_l, indent, box_inner_w = compute_card_geometry(
                inner_w, max_w=108, ratio=0.84
            )
            top_bar, div_bar, bot_bar, empty_row = card_chrome_lines(
                "GENERATED PASSWORD OUTPUT", box_inner_w
            )

            score = state.strength_info.get("score", 0)
            rating = state.strength_info.get("rating", "STRONG")
            entropy_val = state.strength_info.get("entropy", float(len(pwd) * 5.95))

            append_card_chrome(tokens, top_bar, inner_w, pad_l, indent)
            append_card_chrome(tokens, empty_row, inner_w, pad_l, indent)

            pwd_disp = truncate_cwidth(pwd, box_inner_w - 6)
            pwd_cw = get_cwidth(pwd_disp)
            p_pad = max(0, (box_inner_w - pwd_cw) // 2)
            p_rem = max(0, box_inner_w - p_pad - pwd_cw)
            pad_r = max(0, inner_w - pad_l - card_w)
            tokens.append(("class:border", "|"))
            tokens.append(("", indent + "│" + (" " * p_pad)))
            tokens.append(("class:header", pwd_disp))
            tokens.append(("", (" " * p_rem) + "│" + (" " * pad_r)))
            tokens.append(("class:border", "|\n"))

            append_card_chrome(tokens, empty_row, inner_w, pad_l, indent)
            append_card_chrome(tokens, div_bar, inner_w, pad_l, indent)

            meter_len = max(6, min(20, box_inner_w - 58))
            filled = int((score / 100) * meter_len)
            meter = "█" * filled + "░" * (meter_len - filled)
            if box_inner_w >= 70:
                left_meta = f"  Rating: {rating} · Score: [{meter}] {score}/100"
                right_meta = f"Entropy: ~{entropy_val:.1f} Bits  "
            else:
                left_meta = f"  Score: [{meter}] {score}/100"
                right_meta = f"~{entropy_val:.0f}b  "
            append_card_row(
                tokens, left_meta, right_meta, card_w, box_inner_w, inner_w, pad_l, indent, ""
            )

            details = state.strength_info.get("details", {})
            has_low = details["has_lowercase"] if "has_lowercase" in details else any(c.islower() for c in pwd)
            has_upp = details["has_uppercase"] if "has_uppercase" in details else any(c.isupper() for c in pwd)
            has_num = details["has_numbers"] if "has_numbers" in details else any(c.isdigit() for c in pwd)
            has_sym = details["has_symbols"] if "has_symbols" in details else any(not c.isalnum() for c in pwd)
            m_low = "✓" if has_low else "✗"
            m_upp = "✓" if has_upp else "✗"
            m_num = "✓" if has_num else "✗"
            m_sym = "✓" if has_sym else "✗"

            if box_inner_w >= 78:
                comp_left = f"  Composition: [{m_low} a-z Lower]  [{m_upp} A-Z Upper]"
                comp_right = f"[{m_num} 0-9 Digits]  [{m_sym} Symbols]  "
            else:
                comp_left = f"  Composition: [{m_low} Lower] [{m_upp} Upper] [{m_num} Digits] [{m_sym} Symbols]"
                comp_right = f"Len: {len(pwd)}c  "
            append_card_row(
                tokens, comp_left, comp_right, card_w, box_inner_w, inner_w, pad_l, indent, ""
            )

            append_card_chrome(tokens, div_bar, inner_w, pad_l, indent)

            for idx, item in enumerate(RESULT_ACTION_ITEMS):
                is_sel = idx == state.selected["result"]
                cursor = " ▶ " if is_sel else "   "
                append_card_row(
                    tokens,
                    f"{cursor}{item['icon']} {item['title']}",
                    f"[ {item['badge']} ]",
                    card_w,
                    box_inner_w,
                    inner_w,
                    pad_l,
                    indent,
                    "class:selected_bar" if is_sel else "class:unselected_title",
                )

            append_card_chrome(tokens, bot_bar, inner_w, pad_l, indent)
            if state.flash_message:
                append_centered_notice(tokens, state.flash_message, inner_w)
            append_blank_frame_rows(tokens, pad_bot, inner_w)
            return tokens

        return tokens

    return Window(content=FormattedTextControl(_render_body))


def _resolve_output(output: Optional[Any]) -> Any:
    if output is not None:
        return output
    try:
        from prompt_toolkit.output.defaults import create_output

        return create_output(always_prefer_tty=True)
    except Exception:
        from prompt_toolkit.output import DummyOutput

        return DummyOutput()


def run_passbox_state_machine(output: Optional[Any] = None) -> Optional[Tuple[str, Any]]:
    """Run the unified single-session state machine without flickering."""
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
        if view in LIST_VIEW_CONFIG:
            items_len = len(_get_list_items(state, view))
            state.selected[view] = (state.selected[view] - 1) % items_len
        elif view == "custom_studio":
            state.selected["custom_row"] = (state.selected["custom_row"] - 1) % 4
        elif view == "result":
            state.selected["result"] = (state.selected["result"] - 1) % len(RESULT_ACTION_ITEMS)

    @kb.add("down")
    @kb.add("j")
    def _on_down(event):
        view = state.current_view
        if view in LIST_VIEW_CONFIG:
            items_len = len(_get_list_items(state, view))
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
            elif key in ("social", "banking", "work", "device"):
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
                all_creds = excel_storage.get_all_credentials(mask_passwords=True)
                categories = sorted({c.get("category", "NONE") for c in all_creds if c.get("category")})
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
                if view in LIST_VIEW_CONFIG:
                    items_len = len(_get_list_items(state, view))
                    idx = num - 1
                    if idx < items_len:
                        state.selected[view] = idx
                        _on_enter(event)
            return _jump
        kb.add(str(i))(_make_jump(i))

    root_container = HSplit([
        create_framed_header_window(),
        create_body_window(state),
        create_framed_footer_window(state),
    ])

    app = Application(
        layout=Layout(root_container),
        key_bindings=kb,
        style=APP_STYLE,
        full_screen=True,
        mouse_support=False,
        output=_resolve_output(output),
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
    """Create a framed prompt_toolkit Application wrapping `body_content`."""
    state = PassBoxState()
    header_window = create_framed_header_window()

    if body_content is None:
        body_control = FormattedTextControl(
            [("", "\n"), ("class:hotkey", "  Use Arrow keys to navigate. Press [q] to exit.\n")]
        )
    elif isinstance(body_content, FormattedTextControl):
        body_control = body_content
    else:
        body_control = FormattedTextControl(body_content)

    body_window = Window(content=body_control)
    footer_window = create_framed_footer_window(
        state,
        status_left=status_left,
        hotkey_text=hotkey_text,
    )

    root_container = HSplit([
        header_window,
        body_window,
        footer_window,
    ])

    return Application(
        layout=Layout(root_container),
        key_bindings=custom_key_bindings or KeyBindings(),
        style=APP_STYLE,
        full_screen=full_screen,
        mouse_support=False,
        output=_resolve_output(output),
    )


def select_floating_card_menu(
    menu_items: List[dict],
    status_left: Optional[str] = None,
    hotkey_text: Optional[str] = None,
    output: Optional[Any] = None,
) -> Optional[str]:
    """Single menu selector inside the PassBox frame."""
    selected_idx = [0]

    def get_menu_formatted_text():
        term_width, term_height = get_terminal_dimensions(get_app)
        inner_w, pad_top, pad_bottom = compute_body_padding(
            term_width, term_height, len(menu_items) + 4
        )
        title_clean = (status_left or "MENU").strip("● ").strip()
        tokens: List[Tuple[str, str]] = []
        append_blank_frame_rows(tokens, pad_top, inner_w)
        tokens.extend(
            render_list_items(menu_items, selected_idx[0], inner_w, term_width, menu_title=title_clean)
        )
        append_blank_frame_rows(tokens, pad_bottom, inner_w)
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

    app = create_passbox_app(
        body_content=FormattedTextControl(get_menu_formatted_text),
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
    """Render any notice, success, or confirmation card inside the full-screen frame."""

    def get_modal_formatted_text():
        term_width, term_height = get_terminal_dimensions(get_app)
        inner_w, pad_top, pad_bottom = compute_body_padding(
            term_width, term_height, len(message_lines) + 4
        )
        max_line_cw = max((get_cwidth(line) for line in message_lines), default=40)
        card_w = min(inner_w - 4, max(52, max_line_cw + 6))
        pad_l = max(0, (inner_w - card_w) // 2)
        indent = " " * pad_l

        title_cw = get_cwidth(title)
        dash_len = max(0, card_w - title_cw - 5)
        box_top = "┌── " + title + " " + ("─" * dash_len) + "┐"
        box_bot = "└" + ("─" * (card_w - 2)) + "┘"

        tokens: List[Tuple[str, str]] = []
        append_blank_frame_rows(tokens, pad_top, inner_w)
        append_card_chrome(tokens, box_top, inner_w, pad_l, indent)

        for line in message_lines:
            l_cw = get_cwidth(line)
            rem_space = max(0, card_w - 4 - l_cw)
            append_card_chrome(tokens, "│ " + line + (" " * rem_space) + " │", inner_w, pad_l, indent)

        append_card_chrome(tokens, box_bot, inner_w, pad_l, indent)
        append_blank_frame_rows(tokens, pad_bot, inner_w)
        return tokens

    kb = KeyBindings()

    @kb.add("enter")
    @kb.add("space")
    @kb.add("q")
    @kb.add("escape")
    def _exit_modal(event):
        event.app.exit()

    app = create_passbox_app(
        body_content=FormattedTextControl(get_modal_formatted_text),
        custom_key_bindings=kb,
        full_screen=True,
        output=output,
        status_left=status_left,
        hotkey_text=hotkey_text,
    )
    app.run()
