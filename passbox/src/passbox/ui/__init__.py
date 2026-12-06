"""
PassBox UI Package (`passbox.ui`).

Consolidates terminal presentation modules:
  - `passbox.ui.theme`: Aesthetics, color tokens, icons, and Rich console instance.
  - `passbox.ui.formatters`: Output cards, Rich tables, banners, and visual formatters.
  - `passbox.ui.widgets`: Interactive input widgets and sliders.
  - `passbox.ui.components`: Shared framed layout, card chrome, and credential form helpers.
  - `passbox.ui.flows`: Interactive prompt screens, dialogs, and menu workflows.
"""

from passbox.ui import theme
from passbox.ui import formatters
from passbox.ui import widgets
from passbox.ui import components
from passbox.ui import flows
from passbox.ui import app
from passbox.ui.app import (
    create_passbox_app,
    select_main_menu,
    select_vault_menu,
    select_settings_menu,
)

from passbox.ui.theme import get_header_ansi, get_header_formatted_text
from passbox.ui.widgets import create_header_window
from passbox.ui.formatters import (
    display_header,
    display_password_box,
    display_strength_info,
    display_credential_preview_card,
    display_full_credential_details,
    render_credentials_table,
)
from passbox.ui.flows import (
    start_interactive_ui,
    handle_generate_flow,
    handle_check_strength_flow,
    handle_vault_flow,
    handle_search_credentials_flow,
    handle_saved_credentials_flow,
    handle_settings_flow,
    authenticate_user,
)

__all__ = [
    "theme",
    "formatters",
    "widgets",
    "components",
    "flows",
    "app",
    "create_passbox_app",
    "select_main_menu",
    "select_vault_menu",
    "select_settings_menu",
    "get_header_ansi",
    "get_header_formatted_text",
    "create_header_window",
    "display_header",
    "display_password_box",
    "display_strength_info",
    "display_credential_preview_card",
    "display_full_credential_details",
    "render_credentials_table",
    "start_interactive_ui",
    "handle_generate_flow",
    "handle_check_strength_flow",
    "handle_vault_flow",
    "handle_search_credentials_flow",
    "handle_saved_credentials_flow",
    "handle_settings_flow",
    "authenticate_user",
]
