"""
Interactive UI Flows & Screens for PassBox (`passbox.ui.flows`).

Orchestrates interactive menu workflows using prompt_toolkit and Rich:
  - Master Password Authentication & Setup Flow
  - Password Generation Flow (Presets & Custom Live Sliders)
  - Password Strength Checker Flow
  - Vault Management Flows (Add, View, Search, Filter, Reveal, Edit, Delete)
  - Security Health Audit Flow
  - Backup Export & Import Restore Flows
  - Settings Flow
"""

import sys
from typing import Any, Dict, List, Optional

from passbox import backup, excel_storage
from passbox.audit import audit_vault
from passbox.ui.theme import console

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
    """Authenticate user via Master Password or guide through First-Time Setup."""
    from passbox.ui.auth_flow import render_auth_login_screen

    return render_auth_login_screen()


def handle_generate_flow(custom_length: Optional[int] = None) -> None:
    """Interactive password generation workflow supporting presets and custom builds."""
    from passbox.ui.generator_flow import (
        generated_password_dashboard_flow,
        start_generator_journey_flow,
    )

    if custom_length is not None:
        generated_password_dashboard_flow(
            {
                "length": custom_length,
                "include_lowercase": True,
                "include_uppercase": True,
                "include_numbers": True,
                "include_symbols": True,
                "symbols_set": None,
            }
        )
    else:
        start_generator_journey_flow()


def handle_check_strength_flow() -> None:
    """Interactive password strength checking workflow."""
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
            if action == "save":
                _handle_add_new_credential_flow(carried_password=entered_pwd)
                return
            if action == "back" or action is None:
                return


def handle_vault_flow() -> None:
    """Interactive PassBox Vault workflow (Save, View, Audit, Export & Import)."""
    from passbox.ui.app import select_vault_menu

    handlers = {
        "add": _handle_add_new_credential_flow,
        "search": _handle_view_search_vault_flow,
        "audit": _handle_security_audit_flow,
        "category": _handle_filter_category_flow,
        "export": _handle_export_backup_flow,
        "import": _handle_import_backup_flow,
    }
    while True:
        sub_choice = select_vault_menu()
        if sub_choice is None or sub_choice == "back":
            break
        handler = handlers.get(sub_choice)
        if handler:
            handler()


def _handle_add_new_credential_flow(carried_password: Optional[str] = None) -> None:
    """Add / Save New Credential Flow inside the PassBox Form Studio."""
    from passbox.ui.app import show_notice_modal_screen
    from passbox.ui.vault_add_flow import render_add_credential_form_screen

    res = render_add_credential_form_screen(
        carried_password=carried_password,
        default_category=get_session_category(),
    )
    if res is None:
        return

    site_name = res["site_name"]
    username = res["username"]
    category = res["category"]
    password = res["password"]
    notes = res["notes"]

    save_mode = "update" if excel_storage.check_duplicate(site_name, username) else "new"
    excel_storage.save_credential(
        site_name=site_name,
        username=username,
        password=password,
        category=category,
        notes=notes,
        mode=save_mode,
    )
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
    """View and search saved vault credentials."""
    from passbox.ui.vault_viewer_flow import render_vault_viewer_screen

    render_vault_viewer_screen()


def handle_search_credentials_flow() -> None:
    """Intelligent Vault Search workflow."""
    _handle_view_search_vault_flow()


def handle_saved_credentials_flow() -> None:
    """Saved credentials explorer."""
    _handle_view_search_vault_flow()


def format_audit_modal_lines(audit_data: Dict[str, Any], fallback_total: int = 0) -> List[str]:
    """Build formatted summary lines for the security audit notice modal."""
    total = audit_data.get("total_credentials", fallback_total)
    health_score = audit_data.get("security_score", 100)
    grade = audit_data.get("grade", "A")
    weak_count = audit_data.get("weak_count", 0)
    reused_count = audit_data.get("reused_count", 0)
    missing_count = audit_data.get("missing_count", 0)
    issues = audit_data.get("issues", [])

    lines = [
        f"Total Accounts Audited : {total}",
        f"Vault Health Score     : {health_score}/100 (Grade: {grade})",
        f"Weak Passwords Found   : {weak_count}",
        f"Reused Passwords Found : {reused_count}",
        f"Missing Passwords      : {missing_count}",
        "",
    ]
    if weak_count == 0 and reused_count == 0 and missing_count == 0:
        lines.append("✓ Excellent! All vault passwords are strong and unique.")
    else:
        lines.append("⚠️ Recommendation: Update weak, missing, or duplicate passwords.")
        for issue_item in issues[:4]:
            site = issue_item.get("site_name", "NONE")
            user = issue_item.get("username", "NONE")
            issue_txt = ", ".join(issue_item.get("issues", []))
            lines.append(f"  • {site} ({user}): {issue_txt}")
        if len(issues) > 4:
            lines.append(f"  ... and {len(issues) - 4} more flagged account(s).")
    lines.append("")
    lines.append("Press [Enter] to return to Vault...")
    return lines


def _handle_security_audit_flow() -> None:
    """Run security audit on vault credentials and display health report."""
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
    lines = format_audit_modal_lines(audit_data, fallback_total=len(unmasked))
    show_notice_modal_screen(
        title="🛡️ VAULT SECURITY AUDIT & HEALTH CHECK",
        message_lines=lines,
        status_left=" ● SECURITY AUDIT ",
        hotkey_text=" [Enter] Continue ",
    )


def _show_category_credentials_modal(category_name: str, all_creds: Optional[List[Dict[str, Any]]] = None) -> None:
    """Show credentials belonging to `category_name` in a notice modal."""
    from passbox.ui.app import show_notice_modal_screen

    creds = all_creds if all_creds is not None else excel_storage.get_all_credentials(mask_passwords=True)
    filtered = [c for c in creds if c.get("category", "NONE") == category_name]
    lines = [f"Found {len(filtered)} credential(s) in category '{category_name}':", ""]
    for item in filtered[:8]:
        lines.append(f"• {item.get('site_name', 'N/A')} ({item.get('username', 'N/A')})")
    if len(filtered) > 8:
        lines.append(f"... and {len(filtered) - 8} more.")
    lines.append("")
    lines.append("Press [Enter] to return...")

    show_notice_modal_screen(
        title=f"📁 CATEGORY: {category_name}",
        message_lines=lines,
        status_left=" ● CATEGORY VIEW ",
        hotkey_text=" [Enter] Continue ",
    )


def _handle_filter_category_flow() -> None:
    """Filter saved credentials by category with framed menu."""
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

    categories = sorted({c.get("category", "NONE") for c in all_creds if c.get("category")}) or ["NONE"]
    cat_items = [
        {
            "key": cat,
            "num": str(idx + 1),
            "icon": "📁",
            "title": cat,
            "badge": f"{sum(1 for c in all_creds if c.get('category', 'NONE') == cat)} Logins",
        }
        for idx, cat in enumerate(categories)
    ]
    cat_items.append(
        {
            "key": "back",
            "num": str(len(cat_items) + 1),
            "icon": "↩",
            "title": "Back to Vault Menu",
            "badge": "Return",
        }
    )

    selected_cat = select_floating_card_menu(
        menu_items=cat_items,
        status_left=" ● CATEGORY FILTER ",
        hotkey_text=" [↑/↓] Select Category  •  [Enter] View  •  [q] Back ",
    )
    if selected_cat is None or selected_cat == "back":
        return

    _show_category_credentials_modal(selected_cat, all_creds=all_creds)


def _run_export_and_notify(export_format: str) -> None:
    """Export vault to 'json' or 'csv' and display the result modal."""
    from passbox.ui.app import show_notice_modal_screen

    if export_format == "json":
        success, msg, out_path = backup.export_vault_json()
        title_txt = "✓ JSON EXPORT SUCCESSFUL"
    else:
        success, msg, out_path = backup.export_vault_csv()
        title_txt = "✓ CSV EXPORT SUCCESSFUL"

    if success:
        show_notice_modal_screen(
            title=title_txt,
            message_lines=[msg, f"Location : {out_path}", "", "Press [Enter] to return..."],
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


def _handle_export_backup_flow() -> None:
    """Export vault credentials to JSON or CSV backup."""
    from passbox.ui.app import EXPORT_MENU_ITEMS, select_floating_card_menu

    export_choice = select_floating_card_menu(
        menu_items=EXPORT_MENU_ITEMS,
        status_left=" ● EXPORT VAULT ",
        hotkey_text=" [↑/↓] Select Format  •  [Enter] Export  •  [q] Back ",
    )
    if export_choice in ("json", "csv"):
        _run_export_and_notify(export_choice)


def _handle_import_backup_flow() -> None:
    """Import & Restore credentials from a JSON or CSV backup file."""
    from passbox.ui.vault_import_flow import render_vault_import_screen

    render_vault_import_screen()


def handle_settings_flow() -> None:
    """Display system settings and allow master password change."""
    from passbox.ui.app import select_settings_menu

    handlers = {
        "password": _handle_change_master_password_flow,
        "export": _handle_export_backup_flow,
        "import": _handle_import_backup_flow,
    }
    while True:
        action = select_settings_menu()
        if action is None or action == "back":
            break
        handler = handlers.get(action)
        if handler:
            handler()


def _handle_change_master_password_flow() -> None:
    """Prompt user to verify and change master password."""
    from passbox.ui.password_change_flow import render_password_change_screen

    render_password_change_screen()


def start_interactive_ui() -> None:
    """Main interactive loop for PassBox terminal application."""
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
                _show_category_credentials_modal(payload)
            elif action == "export_json":
                _run_export_and_notify("json")
            elif action == "export_csv":
                _run_export_and_notify("csv")
            elif action == "import_vault":
                _handle_import_backup_flow()
            elif action == "change_password":
                _handle_change_master_password_flow()

    except (KeyboardInterrupt, EOFError):
        console.print("\n\n[bold yellow]Exiting PassBox. Goodbye! 👋[/bold yellow]\n")
        sys.exit(0)
