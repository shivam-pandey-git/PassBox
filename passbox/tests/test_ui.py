"""
Unit tests for PassBox UI module (`src/passbox/ui/`).
"""

from passbox.ui import theme
from passbox.ui import formatters
from passbox.ui.flows import set_session_category, get_session_category
from passbox import terminal


def test_theme_constants():
    """Verify theme styling tokens and icons."""
    assert theme.COLOR_PRIMARY == "cyan"
    assert theme.ICON_VAULT == "🔐"
    assert theme.console is not None


def test_session_category_state():
    """Verify session category setter and getter."""
    set_session_category("Banking")
    assert get_session_category() == "Banking"
    set_session_category("Social Media")
    assert get_session_category() == "Social Media"


def test_formatters_render_without_crashing():
    """Verify formatters execute without throwing errors."""
    # Test banner
    theme.print_two_tone_banner("PBX")

    # Test password box
    formatters.display_password_box("Secret123!")

    # Test strength info
    strength_dummy = {
        "score": 90,
        "rating": "STRONG",
        "suggestions": ["Great password!"],
        "details": {"length": 16, "has_lowercase": True, "has_uppercase": True, "has_numbers": True, "has_symbols": True},
    }
    formatters.display_strength_info(strength_dummy)
    formatters.display_strength_breakdown_table(strength_dummy["details"])

    # Test preview card
    formatters.display_credential_preview_card(
        site_name="Google",
        username="user@gmail.com",
        password="password123",
        category="Work",
        notes="Primary account",
    )

    # Test credentials table
    creds = [
        {"site_name": "Google", "username": "user@gmail.com", "password": "••••••••", "category": "Work", "notes": "None", "last_updated": "2026-08-18"},
    ]
    formatters.render_credentials_table(creds)

    # Test audit report display
    audit_data = {
        "security_score": 85,
        "grade": "B",
        "total_credentials": 1,
        "reused_count": 0,
        "weak_count": 0,
        "missing_count": 0,
        "issues": [],
    }
    formatters.display_audit_report(audit_data)


def test_terminal_facade_exports():
    """Verify backward compatibility of passbox.terminal facade."""
    assert hasattr(terminal, "start_interactive_ui")
    assert hasattr(terminal, "display_header")
    assert hasattr(terminal, "display_password_box")
    assert hasattr(terminal, "display_strength_info")
    assert hasattr(terminal, "handle_generate_flow")
    assert hasattr(terminal, "handle_vault_flow")


def test_responsive_header_realtime():
    """Verify real-time responsive header outputs for different terminal widths."""
    from passbox.ui import get_header_ansi, get_header_formatted_text, create_header_window

    # Wide viewport (>= 72 cols)
    wide_ansi = get_header_ansi(term_width=80)
    assert "Secure Password Generator & Manager" in wide_ansi
    assert "⣿" in wide_ansi

    # Narrow viewport (< 72 cols)
    narrow_ansi = get_header_ansi(term_width=60)
    assert "Secure Password Generator & Manager" in narrow_ansi
    assert "█▀█" in narrow_ansi
    assert "⣿" not in narrow_ansi  # Braille omitted in narrow mode

    # prompt_toolkit controls
    fmt = get_header_formatted_text()
    assert fmt is not None

    win = create_header_window()
    assert win is not None


def test_create_passbox_app():
    """Verify create_passbox_app builds an Application with responsive Block A header."""
    from passbox.ui import create_passbox_app

    app = create_passbox_app(full_screen=False)
    assert app is not None
    assert app.layout is not None


def test_responsive_footer_realtime():
    """Verify real-time responsive footer tokens across different widths."""
    from passbox.ui.widgets import get_footer_formatted_text, create_footer_window

    footer_tokens = get_footer_formatted_text()
    assert len(footer_tokens) > 0

    win = create_footer_window()
    assert win is not None
    assert win.height == 1


def test_generator_journey_flow_exports():
    """Verify generator_flow components exist and initialize."""
    from passbox.ui.generator_flow import (
        PRESET_MENU_ITEMS,
        select_preset_menu,
        custom_builder_studio_flow,
    )
    assert len(PRESET_MENU_ITEMS) >= 6
    assert callable(select_preset_menu)
    assert callable(custom_builder_studio_flow)


def test_all_menus_linked():
    """Verify that all main and sub-menus initialize cleanly."""
    from passbox.ui import select_main_menu, select_vault_menu, select_settings_menu

    assert callable(select_main_menu)
    assert callable(select_vault_menu)
    assert callable(select_settings_menu)


def test_custom_studio_defaults_to_high_strength():
    """Verify Custom Password Studio defaults to High difficulty."""
    from passbox.ui.app import PassBoxState, STRENGTH_PRESETS

    state = PassBoxState()
    assert STRENGTH_PRESETS[state.custom_strength_idx]["name"] == "High"


def test_create_passbox_app_respects_custom_footer(monkeypatch):
    """Verify create_passbox_app renders custom status_left and hotkey_text in Zone C footer."""
    from types import SimpleNamespace
    from passbox.ui import app as ui_app

    fake_app = SimpleNamespace(output=SimpleNamespace(get_size=lambda: SimpleNamespace(columns=100, rows=30)))
    monkeypatch.setattr(ui_app, "get_app", lambda: fake_app)

    app = ui_app.create_passbox_app(
        full_screen=False,
        status_left=" ● VAULT LOCKED ",
        hotkey_text=" [Enter] Unlock ",
    )
    footer_win = app.layout.container.children[-1]
    footer_text = "".join(t[1] for t in footer_win.content.text())

    assert "● VAULT LOCKED" in footer_text
    assert "[Enter] Unlock" in footer_text
    assert "VAULT UNLOCKED" not in footer_text


def test_result_view_renders_accurate_composition(monkeypatch):
    """Verify result view displays ✓/✗ dynamically for generated password categories."""
    from types import SimpleNamespace
    from passbox.strength import evaluate_password_strength
    from passbox.ui import app as ui_app

    fake_app = SimpleNamespace(output=SimpleNamespace(get_size=lambda: SimpleNamespace(columns=100, rows=30)))
    monkeypatch.setattr(ui_app, "get_app", lambda: fake_app)

    state = ui_app.PassBoxState()
    state.push_view("result")
    state.generated_password = "4829"
    state.strength_info = evaluate_password_strength("4829")

    body_win = ui_app.create_body_window(state)
    body_text = "".join(t[1] for t in body_win.content.text())

    assert "[✗ a-z Lower]" in body_text
    assert "[✗ A-Z Upper]" in body_text
    assert "[✓ 0-9 Digits]" in body_text
    assert "[✗ Symbols]" in body_text
    assert f"~{state.strength_info['entropy']:.1f} Bits" in body_text


def test_strength_dashboard_displays_counts_and_entropy(monkeypatch):
    """Verify strength dashboard renders real category counts and bit entropy."""
    from types import SimpleNamespace
    from passbox.strength import evaluate_password_strength
    from passbox.ui import strength_flow

    fake_app = SimpleNamespace(output=SimpleNamespace(get_size=lambda: SimpleNamespace(columns=100, rows=30)))
    monkeypatch.setattr(strength_flow, "get_app", lambda: fake_app)

    captured_tokens = []

    class _FakePromptApp:
        def __init__(self, body_content):
            self.body_content = body_content

        def run(self):
            captured_tokens.extend(self.body_content.text())
            return "back"

    monkeypatch.setattr(
        strength_flow,
        "create_passbox_app",
        lambda body_content, **kwargs: _FakePromptApp(body_content),
    )

    res = strength_flow.render_strength_dashboard_screen("Ab12")
    assert res == "back"

    rendered = "".join(t[1] for t in captured_tokens)
    expected_entropy = evaluate_password_strength("Ab12")["entropy"]
    assert f"~{expected_entropy:.1f} Bits" in rendered
    assert "[✓ Lower: 1]" in rendered
    assert "[✓ Upper: 1]" in rendered
    assert "[✓ Digits: 2]" in rendered
    assert "[✗ Symbols: 0]" in rendered


def test_app_style_uses_light_slate_palette():
    """Verify APP_STYLE uses the light slate & cobalt theme instead of black/yellow."""
    from passbox.ui.app import APP_STYLE

    rules = dict(APP_STYLE.style_rules)
    assert "bg:#f4f6fb" in rules[""]
    assert "#0d1117" not in rules[""]
    assert "#ffff00" not in rules["border"]
    assert "#ffd700" not in rules["selected_bar"]
    assert "bg:#bfdbfe" in rules["selected_bar"]


def test_shared_ui_components_helpers():
    """Verify shared layout, row alignment, and truncation helpers."""
    from passbox.ui.components import (
        compute_body_padding,
        compute_card_geometry,
        make_box_row,
        truncate_cwidth,
    )

    inner_w, pad_top, pad_bot = compute_body_padding(100, 30, 10)
    assert inner_w == 98
    assert pad_top + pad_bot == 7

    card_w, pad_l, indent, box_inner_w = compute_card_geometry(inner_w)
    assert box_inner_w == card_w - 2
    assert len(indent) == pad_l

    row = make_box_row("Left", "Right", 20)
    assert len(row) == 20
    assert row.startswith("Left") and row.endswith("Right")

    assert truncate_cwidth("abcdefghij", 6) == "abc..."
    assert truncate_cwidth("abcdefghij", 6, from_start=True) == "...hij"


def test_credential_form_shared_for_add_and_edit(monkeypatch):
    """Verify vault_add_flow and vault_edit_flow delegate to shared form helper."""
    from passbox.ui import components, vault_add_flow, vault_edit_flow
    from passbox import excel_storage

    captured_calls = []

    def _fake_form(**kwargs):
        captured_calls.append(kwargs)
        return {
            "site_name": "GitHub",
            "username": "octocat",
            "category": "Work & Email",
            "password": "NewPassword123!",
            "notes": "Updated",
        }

    monkeypatch.setattr(components, "render_credential_form_screen", _fake_form)
    monkeypatch.setattr(vault_add_flow, "render_credential_form_screen", _fake_form)
    monkeypatch.setattr(vault_edit_flow, "render_credential_form_screen", _fake_form)

    add_res = vault_add_flow.render_add_credential_form_screen(
        carried_password="SeedPassword!", default_category="Work & Email"
    )
    assert add_res["site_name"] == "GitHub"
    assert captured_calls[0]["initial_password"] == "SeedPassword!"
    assert captured_calls[0]["save_label"] == "Save"

    monkeypatch.setattr(excel_storage, "get_unmasked_password", lambda s, u: "OldPass!")
    monkeypatch.setattr(excel_storage, "update_credential", lambda **kw: True)
    monkeypatch.setattr(vault_edit_flow, "show_notice_modal_screen", lambda **kw: None)

    updated = vault_edit_flow.render_edit_credential_screen(
        {"site_name": "GitHub", "username": "octocat", "category": "Work & Email", "notes": "Old"}
    )
    assert updated is True
    assert captured_calls[1]["initial_password"] == "OldPass!"
    assert captured_calls[1]["save_label"] == "Save Changes"
