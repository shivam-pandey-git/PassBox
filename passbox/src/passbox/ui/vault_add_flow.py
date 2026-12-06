"""
Add / Save New Credential Flow (`passbox.ui.vault_add_flow`).

Full-screen interactive Form Studio inside the PassBox framed container:
  - Interactive Fields: Service Name, Username/Email, Category dial, Password, Notes
  - In-form Live Generator button
  - Duplicate check & preview before saving
"""

from typing import Dict, Optional

from passbox.ui.components import CATEGORIES, render_credential_form_screen

__all__ = ["CATEGORIES", "render_add_credential_form_screen"]


def render_add_credential_form_screen(
    carried_password: Optional[str] = None,
    default_category: Optional[str] = None,
) -> Optional[Dict[str, str]]:
    """Render the Add / Save New Credential Form inside the PassBox frame."""
    return render_credential_form_screen(
        title="ADD / SAVE NEW CREDENTIAL",
        subtitle="  Fill in credential fields (press Tab/Enter to move)",
        status_left=" ● ADD CREDENTIAL ",
        save_label="Save",
        initial_category=default_category,
        initial_password=carried_password or "",
        gen_notice="✓ Generated fresh secure password!",
    )
