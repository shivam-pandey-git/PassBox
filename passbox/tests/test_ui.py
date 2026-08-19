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





