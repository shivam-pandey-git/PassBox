"""
Terminal User Interface (UI) module facade for PassBox.

Maintains backward compatibility by exposing UI presentation, widgets, and flows
from the modular `passbox.ui` subpackage.
"""

from passbox.ui.theme import (
    console,
    print_two_tone_banner,
    PASSBOX_THEME,
)
from passbox.ui.formatters import (
    display_header,
    display_password_box,
    display_strength_info,
    display_strength_breakdown_table,
    display_credential_preview_card,
    display_full_credential_details,
    render_credentials_table,
    display_audit_report,
    display_import_summary_card,
)
from passbox.ui.widgets import (
    get_key,
    pause_prompt,
    interactive_strength_selector,
    interactive_length_slider,
    interactive_pin_slider,
)
from passbox.ui.flows import (
    set_session_category,
    get_session_category,
    authenticate_user,
    handle_generate_flow,
    handle_check_strength_flow,
    handle_vault_flow,
    handle_search_credentials_flow,
    handle_saved_credentials_flow,
    handle_settings_flow,
    start_interactive_ui,
)

__all__ = [
    "console",
    "print_two_tone_banner",
    "PASSBOX_THEME",
    "display_header",
    "display_password_box",
    "display_strength_info",
    "display_strength_breakdown_table",
    "display_credential_preview_card",
    "display_full_credential_details",
    "render_credentials_table",
    "display_audit_report",
    "display_import_summary_card",
    "get_key",
    "pause_prompt",
    "interactive_strength_selector",
    "interactive_length_slider",
    "interactive_pin_slider",
    "set_session_category",
    "get_session_category",
    "authenticate_user",
    "handle_generate_flow",
    "handle_check_strength_flow",
    "handle_vault_flow",
    "handle_search_credentials_flow",
    "handle_saved_credentials_flow",
    "handle_settings_flow",
    "start_interactive_ui",
]
