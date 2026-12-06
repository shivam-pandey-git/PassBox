"""
Interactive Credential Edit Studio (`passbox.ui.vault_edit_flow`).

Full-screen interactive Editor Form inside the PassBox framed container:
  - Pre-fills existing credential data (Service, Username, Category, Password, Notes)
  - In-form password generation (`Ctrl+G` / Roll Key)
  - Category selector dial
  - Updates excel_storage record with in-frame validation
"""

from typing import Any, Dict

from passbox import excel_storage
from passbox.ui.app import show_notice_modal_screen
from passbox.ui.components import render_credential_form_screen


def render_edit_credential_screen(item: Dict[str, Any]) -> bool:
    """
    Render the Edit Credential Form inside the PassBox frame.

    Returns True if the credential was updated, False if cancelled.
    """
    old_site = str(item.get("site_name", "NONE"))
    old_user = str(item.get("username", "NONE"))
    old_pass = excel_storage.get_unmasked_password(old_site, old_user) or str(
        item.get("raw_password", item.get("password", "NONE"))
    )
    old_cat = str(item.get("category", "NONE"))
    old_notes = str(item.get("notes", "NONE"))

    res = render_credential_form_screen(
        title="EDIT CREDENTIAL STUDIO",
        subtitle=f"  Modifying: {old_site} ({old_user})",
        status_left=" ● EDIT CREDENTIAL ",
        save_label="Save Changes",
        initial_site=old_site,
        initial_username=old_user,
        initial_category=old_cat,
        initial_password=old_pass,
        initial_notes=old_notes,
        gen_notice="✓ Generated fresh password!",
    )
    if not isinstance(res, dict):
        return False

    success = excel_storage.update_credential(
        old_site=old_site,
        old_user=old_user,
        new_site=res["site_name"],
        new_user=res["username"],
        new_pass=res["password"],
        new_cat=res["category"],
        new_notes=res["notes"],
    )
    if success:
        show_notice_modal_screen(
            title="✓ CREDENTIAL UPDATED",
            message_lines=[
                f"Service  : {res['site_name']}",
                f"Username : {res['username']}",
                f"Category : {res['category']}",
                "",
                "Changes were saved successfully to Vault.",
                "Press [Enter] to return...",
            ],
            status_left=" ● CREDENTIAL UPDATED ",
        )
        return True
    return False
