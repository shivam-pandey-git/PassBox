"""
Interactive UI Flows & Screens for PassBox (`passbox.ui.flows`).

Orchestrates interactive menu workflows using Questionary and Rich:
  - Master Password Authentication & Setup Flow
  - Password Generation Flow (Presets & Custom Live Sliders)
  - Password Strength Checker Flow
  - Vault Management Flows (Add, View, Search, Filter, Reveal, Edit, Delete)
  - Security Health Audit Flow
  - Backup Export & Import Restore Flows
  - Settings Flow
"""

import sys
from pathlib import Path
from typing import Optional, Dict, Any
import questionary
from rich.panel import Panel
from rich.table import Table

from passbox.generator import (
    generate_password,
    PRESETS,
    STANDARD_SYMBOLS,
    BANK_SAFE_SYMBOLS,
    SYMBOL_CHARS,
)
from passbox.strength import evaluate_password_strength
from passbox.clipboard import copy_to_clipboard
from passbox.audit import audit_vault
from passbox import excel_storage
from passbox import config
from passbox import auth
from passbox import backup
from passbox.ui.theme import console
from passbox.ui.widgets import (
    pause_prompt,
    interactive_strength_selector,
    interactive_length_slider,
    interactive_pin_slider,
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

# Global session category state for smart pre-filling
_LAST_SELECTED_CATEGORY: Optional[str] = None


def set_session_category(cat_name: str) -> None:
    """Set active category in session memory for smart pre-filling."""
    global _LAST_SELECTED_CATEGORY
    _LAST_SELECTED_CATEGORY = cat_name


def get_session_category() -> Optional[str]:
    """Get last selected category from session memory."""
    return _LAST_SELECTED_CATEGORY


def authenticate_user() -> bool:
    """
    Authenticate user via Master Password or guide through First-Time Setup in Yellow ASCII frame.

    Returns:
        bool: True if authentication is successful, False otherwise.
    """
    from passbox.ui.auth_flow import render_auth_login_screen
    return render_auth_login_screen()


def _generate_password_prompt_helper() -> str:
    """Prompt user to select a password preset/build and return generated password."""
    from passbox.ui.generator_flow import generate_single_password_interactive
    return generate_single_password_interactive()


def handle_generate_flow(custom_length: Optional[int] = None) -> None:
    """
    Interactive password generation workflow supporting presets and custom builds.

    Args:
        custom_length (Optional[int]): Pre-specified password length from CLI argument.
    """
    from passbox.ui.generator_flow import (
        start_generator_journey_flow,
        generated_password_dashboard_flow,
    )

    if custom_length is not None:
        gen_params = {
            "length": custom_length,
            "include_lowercase": True,
            "include_uppercase": True,
            "include_numbers": True,
            "include_symbols": True,
            "symbols_set": None,
        }
        generated_password_dashboard_flow(gen_params)
    else:
        start_generator_journey_flow()


def handle_check_strength_flow() -> None:
    """
    Interactive password strength checking workflow with full evaluation and actions in Yellow ASCII frame.
    """
    from passbox.ui.strength_flow import (
        prompt_strength_password_screen,
        render_strength_dashboard_screen,
    )

    while True:
        entered_pwd = prompt_strength_password_screen()
        if entered_pwd is None:
            break

        while True:
            action = render_strength_dashboard_screen(entered_pwd)
            if action == "again":
                break
            elif action == "save":
                _handle_add_new_credential_flow(carried_password=entered_pwd)
                return
            elif action == "back" or action is None:
                return





def handle_vault_flow() -> None:
    """Interactive PassBox Vault workflow (Save, View, Audit, Export & Import)."""
    from passbox.ui.app import select_vault_menu

    while True:
        sub_choice = select_vault_menu()

        if sub_choice is None or sub_choice == "back":
            break

        if sub_choice == "add":
            _handle_add_new_credential_flow()
        elif sub_choice == "search":
            _handle_view_search_vault_flow()
        elif sub_choice == "audit":
            _handle_security_audit_flow()
        elif sub_choice == "category":
            _handle_filter_category_flow()
        elif sub_choice == "export":
            _handle_export_backup_flow()
        elif sub_choice == "import":
            _handle_import_backup_flow()



def _handle_add_new_credential_flow(carried_password: Optional[str] = None) -> None:
    """
    Add / Save New Credential Flow inside the Yellow Classic ASCII Framed Form Studio.
    """
    from passbox.ui.vault_add_flow import render_add_credential_form_screen

    session_cat = get_session_category()
    res = render_add_credential_form_screen(carried_password=carried_password, default_category=session_cat)
    if res is None:
        return

    site_name = res["site_name"]
    username = res["username"]
    category = res["category"]
    password = res["password"]
    notes = res["notes"]

    is_dup = excel_storage.check_duplicate(site_name, username)
    save_mode = "update" if is_dup else "new"

    excel_storage.save_credential(
        site_name=site_name,
        username=username,
        password=password,
        category=category,
        notes=notes,
        mode=save_mode,
    )
    from passbox.ui.app import show_notice_modal_screen
    show_notice_modal_screen(
        title="✓ CREDENTIAL SAVED TO VAULT",
        message_lines=[
            f"Service  : {site_name}",
            f"Username : {username}",
            f"Category : {category}",
            f"Status   : Stored securely (Mode: {save_mode})",
            "",
            "Press [Enter] to continue back to menu...",
        ],
        status_left=" ● CREDENTIAL SAVED ",
        hotkey_text=" [Enter] Continue ",
    )



def _handle_view_search_vault_flow() -> None:
    """View and search saved vault credentials with reveal, copy, edit and delete in full-screen frame."""
    from passbox.ui.vault_viewer_flow import render_vault_viewer_screen
    render_vault_viewer_screen()


def handle_search_credentials_flow() -> None:
    """Intelligent Vault Search workflow in Yellow ASCII frame."""
    from passbox.ui.vault_viewer_flow import render_vault_viewer_screen
    render_vault_viewer_screen()


def handle_saved_credentials_flow() -> None:
    """Saved credentials explorer in Yellow ASCII frame."""
    from passbox.ui.vault_viewer_flow import render_vault_viewer_screen
    render_vault_viewer_screen()





def _handle_security_audit_flow() -> None:
    """Run security audit on vault credentials and display health report in Yellow ASCII frame."""
    from passbox.ui.app import show_notice_modal_screen

    unmasked = excel_storage.get_all_credentials(mask_passwords=False)
    if not unmasked:
        show_notice_modal_screen(
            title="🛡️ SECURITY AUDIT (EMPTY VAULT)",
            message_lines=[
                "No credentials found in vault.",
                "Add accounts to perform a security health check.",
                "",
                "Press [Enter] to return...",
            ],
            status_left=" ● AUDIT (0 ENTRIES) ",
            hotkey_text=" [Enter] Continue ",
        )
        return

    audit_data = audit_vault(unmasked)
    total = audit_data.get("total_accounts", len(unmasked))
    health_score = audit_data.get("health_score", 100)
    weak_count = len(audit_data.get("weak_passwords", []))
    reused_count = len(audit_data.get("reused_passwords", []))

    lines = [
        f"Total Accounts Audited : {total}",
        f"Vault Health Score     : {health_score}/100",
        f"Weak Passwords Found   : {weak_count}",
        f"Reused Passwords Found : {reused_count}",
        "",
    ]
    if weak_count == 0 and reused_count == 0:
        lines.append("✓ Excellent! All vault passwords are strong and unique.")
    else:
        lines.append("⚠️ Recommendation: Update weak or duplicate passwords.")
    lines.append("")
    lines.append("Press [Enter] to return to Vault...")

    show_notice_modal_screen(
        title="🛡️ VAULT SECURITY AUDIT & HEALTH CHECK",
        message_lines=lines,
        status_left=" ● SECURITY AUDIT ",
        hotkey_text=" [Enter] Continue ",
    )


def _handle_filter_category_flow() -> None:
    """Filter saved credentials by category with yellow framed menu."""
    from passbox.ui.app import select_floating_card_menu, show_notice_modal_screen

    all_creds = excel_storage.get_all_credentials(mask_passwords=True)
    if not all_creds:
        show_notice_modal_screen(
            title="📁 CATEGORY FILTER (EMPTY VAULT)",
            message_lines=[
                "No saved credentials found in Vault.",
                "",
                "Press [Enter] to return...",
            ],
            status_left=" ● VAULT EMPTY ",
            hotkey_text=" [Enter] Continue ",
        )
        return

    categories = sorted(list({c.get("category", "NONE") for c in all_creds if c.get("category")}))
    if not categories:
        categories = ["NONE"]

    cat_items = []
    for idx, cat in enumerate(categories):
        count = sum(1 for c in all_creds if c.get("category", "NONE") == cat)
        cat_items.append({
            "key": cat,
            "num": str(idx + 1),
            "icon": "📁",
            "title": cat,
            "badge": f"{count} Logins",
        })
    cat_items.append({
        "key": "back",
        "num": str(len(cat_items) + 1),
        "icon": "↩",
        "title": "Back to Vault Menu",
        "badge": "Return",
    })

    selected_cat = select_floating_card_menu(
        menu_items=cat_items,
        status_left=" ● CATEGORY FILTER ",
        hotkey_text=" [↑/↓] Select Category  •  [Enter] View  •  [q] Back ",
    )

    if selected_cat is None or selected_cat == "back":
        return

    filtered = [c for c in all_creds if c.get("category", "NONE") == selected_cat]
    lines = [f"Found {len(filtered)} credential(s) in category '{selected_cat}':", ""]
    for item in filtered[:8]:
        lines.append(f"• {item.get('site_name', 'N/A')} ({item.get('username', 'N/A')})")
    if len(filtered) > 8:
        lines.append(f"... and {len(filtered) - 8} more.")
    lines.append("")
    lines.append("Press [Enter] to return...")

    show_notice_modal_screen(
        title=f"📁 CATEGORY: {selected_cat}",
        message_lines=lines,
        status_left=" ● CATEGORY VIEW ",
        hotkey_text=" [Enter] Continue ",
    )


def _handle_export_backup_flow() -> None:
    """Export vault credentials to JSON or CSV backup with yellow framed menu."""
    from passbox.ui.app import select_floating_card_menu, show_notice_modal_screen

    export_items = [
        {"key": "json", "num": "1", "icon": "📄", "title": "JSON Backup (.json)", "badge": "Full Vault Export"},
        {"key": "csv", "num": "2", "icon": "📊", "title": "CSV Spreadsheet (.csv)", "badge": "Excel Compatible"},
        {"key": "back", "num": "3", "icon": "↩", "title": "Back to Settings", "badge": "Return"},
    ]

    export_choice = select_floating_card_menu(
        menu_items=export_items,
        status_left=" ● EXPORT VAULT ",
        hotkey_text=" [↑/↓] Select Format  •  [Enter] Export  •  [q] Back ",
    )

    if export_choice is None or export_choice == "back":
        return

    if export_choice == "json":
        success, msg, out_path = backup.export_vault_json()
        title_txt = "✓ JSON EXPORT SUCCESSFUL"
    else:
        success, msg, out_path = backup.export_vault_csv()
        title_txt = "✓ CSV EXPORT SUCCESSFUL"

    if success:
        show_notice_modal_screen(
            title=title_txt,
            message_lines=[
                msg,
                f"Location : {out_path}",
                "",
                "Press [Enter] to return...",
            ],
            status_left=" ● EXPORT COMPLETED ",
            hotkey_text=" [Enter] Continue ",
        )
    else:
        show_notice_modal_screen(
            title="❌ EXPORT FAILED",
            message_lines=[msg, "", "Press [Enter] to return..."],
            status_left=" ● ERROR ",
            hotkey_text=" [Enter] Continue ",
        )


def _handle_import_backup_flow() -> None:
    """Import & Restore credentials from a JSON or CSV backup file in full-screen frame."""
    from passbox.ui.vault_import_flow import render_vault_import_screen
    render_vault_import_screen()


def handle_settings_flow() -> None:
    """Display system settings and allow master password change."""
    from passbox.ui.app import select_settings_menu

    while True:
        action = select_settings_menu()

        if action is None or action == "back":
            break

        if action == "password":
            _handle_change_master_password_flow()
        elif action == "export":
            _handle_export_backup_flow()
        elif action == "import":
            _handle_import_backup_flow()


def _handle_change_master_password_flow() -> None:
    """Prompt user to verify and change master password in full-screen frame."""
    from passbox.ui.password_change_flow import render_password_change_screen
    render_password_change_screen()




def start_interactive_ui() -> None:
    """
    Main interactive loop for PassBox terminal application using Zero-Flicker State Machine.
    """
    try:
        if not authenticate_user():
            console.print("[dim]Exiting PassBox.[/dim]\n")
            sys.exit(0)

        from passbox.ui.app import run_passbox_state_machine

        while True:
            res = run_passbox_state_machine()
            if res is None:
                break

            action, payload = res

            if action == "exit":
                console.print("\n[bold cyan]Thank you for using PassBox! 👋[/bold cyan]\n")
                sys.exit(0)

            elif action == "check_strength":
                handle_check_strength_flow()

            elif action == "save_carried":
                _handle_add_new_credential_flow(carried_password=payload)

            elif action == "add_credential":
                _handle_add_new_credential_flow()

            elif action == "search_vault":
                _handle_view_search_vault_flow()

            elif action == "audit_vault":
                _handle_security_audit_flow()

            elif action == "filter_category_view":
                all_creds = excel_storage.get_all_credentials(mask_passwords=True)
                filtered = [c for c in all_creds if c.get("category", "NONE") == payload]
                from passbox.ui.app import show_notice_modal_screen
                lines = [f"Found {len(filtered)} credential(s) in category '{payload}':", ""]
                for item in filtered[:8]:
                    lines.append(f"• {item.get('site_name', 'N/A')} ({item.get('username', 'N/A')})")
                if len(filtered) > 8:
                    lines.append(f"... and {len(filtered) - 8} more.")
                lines.append("")
                lines.append("Press [Enter] to return...")
                show_notice_modal_screen(
                    title=f"📁 CATEGORY: {payload}",
                    message_lines=lines,
                    status_left=" ● CATEGORY VIEW ",
                    hotkey_text=" [Enter] Continue ",
                )

            elif action == "export_json":
                success, msg, out_path = backup.export_vault_json()
                from passbox.ui.app import show_notice_modal_screen
                if success:
                    show_notice_modal_screen(
                        title="✓ JSON EXPORT SUCCESSFUL",
                        message_lines=[
                            msg,
                            f"Location : {out_path}",
                            "",
                            "Press [Enter] to return...",
                        ],
                        status_left=" ● EXPORT COMPLETED ",
                        hotkey_text=" [Enter] Continue ",
                    )
                else:
                    show_notice_modal_screen(
                        title="❌ EXPORT FAILED",
                        message_lines=[msg, "", "Press [Enter] to return..."],
                        status_left=" ● ERROR ",
                        hotkey_text=" [Enter] Continue ",
                    )

            elif action == "export_csv":
                success, msg, out_path = backup.export_vault_csv()
                from passbox.ui.app import show_notice_modal_screen
                if success:
                    show_notice_modal_screen(
                        title="✓ CSV EXPORT SUCCESSFUL",
                        message_lines=[
                            msg,
                            f"Location : {out_path}",
                            "",
                            "Press [Enter] to return...",
                        ],
                        status_left=" ● EXPORT COMPLETED ",
                        hotkey_text=" [Enter] Continue ",
                    )
                else:
                    show_notice_modal_screen(
                        title="❌ EXPORT FAILED",
                        message_lines=[msg, "", "Press [Enter] to return..."],
                        status_left=" ● ERROR ",
                        hotkey_text=" [Enter] Continue ",
                    )


            elif action == "import_vault":
                _handle_import_backup_flow()

            elif action == "change_password":
                _handle_change_master_password_flow()

    except (KeyboardInterrupt, EOFError):
        console.print("\n\n[bold yellow]Exiting PassBox. Goodbye! 👋[/bold yellow]\n")
        sys.exit(0)


