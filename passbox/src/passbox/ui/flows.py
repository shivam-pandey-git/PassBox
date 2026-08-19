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
    Handle Master Password login and first-time setup workflows.

    First-Time Setup: If no master password exists, prompt user to create & confirm one.
    Login Prompt: Demand master password on launch with up to 3 attempts.

    Returns:
        bool: True if authentication is successful, False otherwise.
    """
    from prompt_toolkit.shortcuts import prompt
    from prompt_toolkit.styles import Style

    auth_style = Style.from_dict({
        "prompt": "#00ffff bold",
        "error": "#ff5555 bold",
        "success": "#55ff55 bold",
        "title": "#ffd700 bold",
    })

    console.clear()
    display_header()

    # 1. First-Time Setup Workflow
    if not auth.is_master_password_set():
        console.print("[bold yellow]🔐 First-Time Setup: Master Password Creation[/bold yellow]")
        console.print("[dim]Please create a Master Password to protect your PassBox vault.[/dim]\n")

        while True:
            try:
                pwd1 = prompt("Create Master Password: ", is_password=True, style=auth_style)
            except (KeyboardInterrupt, EOFError):
                return False

            if not pwd1 or not pwd1.strip():
                console.print("[bold red]❌ Master password cannot be empty. Please try again.[/bold red]\n")
                continue

            try:
                pwd2 = prompt("Confirm Master Password: ", is_password=True, style=auth_style)
            except (KeyboardInterrupt, EOFError):
                return False

            if pwd1 != pwd2:
                console.print("[bold red]❌ Passwords do not match. Please try again.[/bold red]\n")
                continue

            auth.set_master_password(pwd1)
            console.print("\n[bold green]✓ Master Password created successfully![/bold green]\n")
            pause_prompt("Press Enter to access PassBox...")
            return True

    # 2. Login Prompt Workflow
    console.print("[bold cyan]🔒 Master Password Authentication Required[/bold cyan]\n")

    attempts = 3
    while attempts > 0:
        try:
            entered_pwd = prompt(f"Enter Master Password ({attempts} attempt(s) left): ", is_password=True, style=auth_style)
        except (KeyboardInterrupt, EOFError):
            return False

        if auth.verify_master_password(entered_pwd):
            return True
        else:
            attempts -= 1
            if attempts > 0:
                console.print(f"[bold red]❌ Incorrect Master Password. {attempts} attempt(s) remaining.[/bold red]\n")
            else:
                console.print("[bold red]⛔ Access Denied: Too many failed attempts.[/bold red]\n")
                pause_prompt("Press Enter to exit...")
                return False

    return False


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
    Interactive password strength checking workflow with full evaluation and actions.
    """
    from prompt_toolkit.shortcuts import prompt
    from prompt_toolkit.styles import Style
    from passbox.ui.app import select_floating_card_menu

    prompt_style = Style.from_dict({"prompt": "#00ffff bold"})

    checker_actions = [
        {"key": "again", "num": "1", "icon": "🔄", "title": "Check Another Password", "badge": "Evaluate"},
        {"key": "copy", "num": "2", "icon": "📋", "title": "Copy Evaluated Password", "badge": "Clipboard"},
        {"key": "save", "num": "3", "icon": "💾", "title": "Save to Vault", "badge": "New Entry"},
        {"key": "back", "num": "4", "icon": "↩", "title": "Back to Main Menu", "badge": "Main Dashboard"},
    ]

    while True:
        console.clear()
        display_header()
        console.print("[bold cyan]💪 Password Strength & Entropy Analyzer[/bold cyan]\n")

        try:
            user_pass = prompt("Enter or paste password to evaluate (Ctrl+C to cancel): ", is_password=False, style=prompt_style)
        except (KeyboardInterrupt, EOFError):
            break

        if not user_pass or not user_pass.strip():
            break

        cleaned_pwd = user_pass.strip()
        strength_info = evaluate_password_strength(cleaned_pwd)

        console.clear()
        display_header()
        display_password_box(cleaned_pwd)
        display_strength_info(strength_info)
        display_strength_breakdown_table(strength_info.get("details", {}))

        action = select_floating_card_menu(
            menu_items=checker_actions,
            status_left=" ● STRENGTH EVALUATED ",
            hotkey_text=" [↑/↓] Select Action  •  [Enter] Confirm  •  [q] Back ",
        )

        if action is None or action == "back":
            break
        elif action == "again":
            continue
        elif action == "copy":
            _, msg = copy_to_clipboard(cleaned_pwd)
            console.print(f"\n[bold green]✓ {msg}[/bold green]")
            pause_prompt("Press Enter to continue...")
        elif action == "save":
            _handle_add_new_credential_flow(carried_password=cleaned_pwd)
            break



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
    Add / Save New Credential Flow:
    All fields are optional (press Enter to set as NONE).
    Carries generated password forward unless overwritten or cleared.
    Smart Category behavior pre-fills if selected in session.
    Renders preview card and asks confirmation before saving.
    """
    console.clear()
    display_header()
    console.print("[bold cyan]➕ Add / Save New Credential[/bold cyan]\n")

    # 1. Service / App Name
    raw_site = questionary.text(
        "Service / App Name (Optional - press Enter to set as NONE):"
    ).ask()
    if raw_site is None:
        return
    site_name = raw_site.strip() if raw_site.strip() else "NONE"

    # 2. Username / Email
    raw_user = questionary.text(
        "Username / Email (Optional - press Enter to set as NONE):"
    ).ask()
    if raw_user is None:
        return
    username = raw_user.strip() if raw_user.strip() else "NONE"

    # 3. Smart Category Selection
    session_cat = get_session_category()
    category = "NONE"
    if session_cat:
        use_session_cat = questionary.confirm(
            f"Use pre-filled session category '{session_cat}'? (y/n)"
        ).ask()
        if use_session_cat:
            category = session_cat

    if category == "NONE":
        from passbox.ui.app import select_floating_card_menu
        cat_items = [
            {"key": "Social Media", "num": "1", "icon": "🌐", "title": "Social Media", "badge": "Online Services"},
            {"key": "Banking & Financial", "num": "2", "icon": "🏦", "title": "Banking & Financial", "badge": "Bank / Cards"},
            {"key": "Work & Email", "num": "3", "icon": "📧", "title": "Work & Email", "badge": "Enterprise"},
            {"key": "ATM / UPI PIN", "num": "4", "icon": "💳", "title": "ATM / UPI / PIN", "badge": "Numeric PIN"},
            {"key": "Device", "num": "5", "icon": "💻", "title": "Device Password", "badge": "Local Device"},
            {"key": "Other / Personal", "num": "6", "icon": "📁", "title": "Other / Personal", "badge": "Custom"},
            {"key": "NONE", "num": "7", "icon": "⏭️", "title": "Skip Category", "badge": "Set as NONE"},
        ]
        cat_choice = select_floating_card_menu(
            menu_items=cat_items,
            status_left=" ● SELECT CATEGORY ",
            hotkey_text=" [↑/↓] Select  •  [Enter] Confirm  •  [q] Skip ",
        )
        if cat_choice and cat_choice != "NONE" and cat_choice != "back":
            category = cat_choice
            set_session_category(category)

    # 4. Password Selection
    password = "NONE"
    from passbox.ui.app import select_floating_card_menu
    if carried_password and carried_password != "NONE":
        pass_items = [
            {"key": "keep", "num": "1", "icon": "✅", "title": "Keep Carried Password", "badge": "Use Generated"},
            {"key": "generate", "num": "2", "icon": "🎲", "title": "Generate New Password", "badge": "Presets & Studio"},
            {"key": "type", "num": "3", "icon": "✍️", "title": "Type My Own Password", "badge": "Custom Entry"},
            {"key": "skip", "num": "4", "icon": "⏭️", "title": "Skip Password", "badge": "Set as NONE"},
        ]
        pass_action = select_floating_card_menu(
            menu_items=pass_items,
            status_left=" ● SET PASSWORD ",
            hotkey_text=" [↑/↓] Select  •  [Enter] Confirm  •  [q] Back ",
        )

        if pass_action is None or pass_action == "back":
            return

        if pass_action == "keep":
            password = carried_password
        elif pass_action == "generate":
            password = _generate_password_prompt_helper()
        elif pass_action == "type":
            raw_p = questionary.password("Enter Password (Optional - press Enter to set as NONE):").ask()
            password = raw_p.strip() if raw_p and raw_p.strip() else "NONE"
        else:
            password = "NONE"
    else:
        pass_items = [
            {"key": "generate", "num": "1", "icon": "🎲", "title": "Generate Secure Password", "badge": "Presets & Studio"},
            {"key": "type", "num": "2", "icon": "✍️", "title": "Type My Own Password", "badge": "Custom Entry"},
            {"key": "skip", "num": "3", "icon": "⏭️", "title": "Skip Password", "badge": "Set as NONE"},
        ]
        pass_action = select_floating_card_menu(
            menu_items=pass_items,
            status_left=" ● SET PASSWORD ",
            hotkey_text=" [↑/↓] Select  •  [Enter] Confirm  •  [q] Back ",
        )

        if pass_action is None or pass_action == "back":
            return

        if pass_action == "generate":
            password = _generate_password_prompt_helper()
        elif pass_action == "type":
            raw_p = questionary.password("Enter Password (Optional - press Enter to set as NONE):").ask()
            password = raw_p.strip() if raw_p and raw_p.strip() else "NONE"
        else:
            password = "NONE"

    # 5. Notes / Remarks
    raw_notes = questionary.text(
        "Notes / Remarks (Optional - press Enter to set as NONE):"
    ).ask()
    notes = raw_notes.strip() if raw_notes and raw_notes.strip() else "NONE"

    # 6. Preview Summary Card
    display_credential_preview_card(
        site_name=site_name,
        username=username,
        password=password,
        category=category,
        notes=notes,
    )

    # 7. Confirmation
    confirm_save = questionary.confirm("Save to Vault? (y/n)").ask()
    if not confirm_save:
        console.print("[yellow]Save operation cancelled.[/yellow]")
        pause_prompt("Press Enter to return...")
        return

    is_dup = excel_storage.check_duplicate(site_name, username)
    save_mode = "new"

    if is_dup:
        console.print(f"\n[bold yellow]⚠️ Credential for '{site_name}' ({username}) already exists![/bold yellow]")
        dup_action = questionary.select(
            "How would you like to proceed?",
            choices=[
                "Update Existing",
                "Save As New",
                "Cancel",
            ],
        ).ask()

        if dup_action is None or dup_action == "Cancel":
            console.print("[dim]Save operation cancelled.[/dim]")
            pause_prompt("Press Enter to continue...")
            return
        elif dup_action == "Update Existing":
            save_mode = "update"
        else:
            save_mode = "save_as_new"

    excel_storage.save_credential(
        site_name=site_name,
        username=username,
        password=password,
        category=category,
        notes=notes,
        mode=save_mode,
    )
    console.print(f"\n[bold green]✓ Credential for '{site_name}' saved successfully to Vault![/bold green]\n")

    if password and password != "NONE":
        if questionary.confirm("Copy password to clipboard? (y/n)").ask():
            _, msg = copy_to_clipboard(password)
            console.print(f"[bold green]{msg}[/bold green]")

    pause_prompt("Press Enter to continue...")


def _handle_view_search_vault_flow() -> None:
    """View and search saved vault credentials with reveal and delete actions."""
    while True:
        console.clear()
        display_header()
        console.print("[bold cyan]👁️ View & Search Vault[/bold cyan]\n")

        creds = excel_storage.get_all_credentials(mask_passwords=True)

        if not creds:
            console.print("[yellow]No saved credentials found in passwords.xlsx.[/yellow]\n")
            pause_prompt("Press Enter to return...")
            break

        render_credentials_table(creds)

        action = questionary.select(
            "Select an option:",
            choices=[
                "🔍 Search Credentials",
                "🔓 Reveal Password",
                "🗑️ Delete Credential",
                "↩ Back to Vault Menu",
            ],
        ).ask()

        if action is None or action == "↩ Back to Vault Menu":
            break

        if action == "🔍 Search Credentials":
            handle_search_credentials_flow()
        elif action == "🔓 Reveal Password":
            _handle_reveal_flow(creds)
        elif action == "🗑️ Delete Credential":
            _handle_delete_flow(creds)


def handle_search_credentials_flow() -> None:
    """Intelligent Fuzzy & Partial Search workflow with interactive result actions."""
    while True:
        console.clear()
        display_header()
        console.print("[bold cyan]🔍 Intelligent Vault Search (Service, Username, Category, Notes)[/bold cyan]\n")

        query = questionary.text("Enter search query (press Enter to cancel):").ask()
        if not query or not query.strip():
            return

        results = excel_storage.search_credentials(query, mask_passwords=True)

        if not results:
            console.print(f"\n[yellow]No credentials found matching query '{query}'.[/yellow]\n")
            again = questionary.confirm("Would you like to search again? (y/n)").ask()
            if again:
                continue
            else:
                break

        console.print(f"\n[bold green]Found {len(results)} matching credential(s) for '{query}':[/bold green]\n")
        render_credentials_table(results)

        item_choices = [f"{idx}. {r['site_name']} ({r['username']})" for idx, r in enumerate(results, start=1)]
        item_choices.extend(["🔍 Search Again", "↩ Back to Vault Menu"])

        chosen_str = questionary.select(
            "Select a credential to perform actions:",
            choices=item_choices,
        ).ask()

        if chosen_str is None or chosen_str == "↩ Back to Vault Menu":
            break

        if chosen_str == "🔍 Search Again":
            continue

        idx = int(chosen_str.split(".")[0]) - 1
        item = results[idx]
        site = item["site_name"]
        user = item["username"]

        action = questionary.select(
            f"Action for '{site}' ({user}):",
            choices=[
                "📋 Copy Password to Clipboard",
                "👁️ View Full Details",
                "✏️ Edit Credential",
                "🗑️ Delete Credential",
                "🔙 Back to Search Results",
            ],
        ).ask()

        if action is None or action == "🔙 Back to Search Results":
            continue

        if action == "📋 Copy Password to Clipboard":
            raw_pwd = excel_storage.get_unmasked_password(site, user) or item.get("raw_password", "NONE")
            if raw_pwd and raw_pwd != "NONE":
                _, msg = copy_to_clipboard(raw_pwd)
                console.print(f"[bold green]{msg}[/bold green]")
            else:
                console.print("[yellow]Password is NONE or empty.[/yellow]")
            pause_prompt("Press Enter to continue...")

        elif action == "👁️ View Full Details":
            raw_pwd = excel_storage.get_unmasked_password(site, user) or item.get("raw_password", "NONE")
            display_full_credential_details(item, raw_pwd)
            pause_prompt("Press Enter to continue...")

        elif action == "✏️ Edit Credential":
            _handle_edit_credential_flow(item)

        elif action == "🗑️ Delete Credential":
            if questionary.confirm(f"Are you sure you want to delete credential '{site}' ({user})?").ask():
                deleted = excel_storage.delete_credential(site, user)
                if deleted:
                    console.print(f"[bold green]✓ Credential '{site}' ({user}) deleted successfully.[/bold green]")
                else:
                    console.print(f"[bold red]❌ Failed to delete credential '{site}'.[/bold red]")
                pause_prompt("Press Enter to continue...")


def _handle_edit_credential_flow(item: Dict[str, Any]) -> None:
    """Interactively edit an existing credential entry."""
    console.print("\n[bold cyan]✏️ Edit Credential Details[/bold cyan]\n")

    old_site = str(item.get("site_name", "NONE"))
    old_user = str(item.get("username", "NONE"))
    old_pass = excel_storage.get_unmasked_password(old_site, old_user) or str(item.get("raw_password", "NONE"))
    old_cat = str(item.get("category", "NONE"))
    old_notes = str(item.get("notes", "NONE"))

    new_site = questionary.text("Service / App Name:", default=old_site).ask()
    if new_site is None:
        return

    new_user = questionary.text("Username / Email:", default=old_user).ask()
    if new_user is None:
        return

    new_pass = questionary.text("Password:", default=old_pass).ask()
    if new_pass is None:
        return

    new_cat = questionary.text("Category:", default=old_cat).ask()
    if new_cat is None:
        return

    new_notes = questionary.text("Notes / Remarks:", default=old_notes).ask()
    if new_notes is None:
        return

    if questionary.confirm("Save changes to Vault? (y/n)").ask():
        success = excel_storage.update_credential(
            old_site=old_site,
            old_user=old_user,
            new_site=new_site.strip() if new_site.strip() else "NONE",
            new_user=new_user.strip() if new_user.strip() else "NONE",
            new_pass=new_pass.strip() if new_pass.strip() else "NONE",
            new_cat=new_cat.strip() if new_cat.strip() else "NONE",
            new_notes=new_notes.strip() if new_notes.strip() else "NONE",
        )
        if success:
            console.print("[bold green]✓ Credential updated successfully![/bold green]")
        else:
            console.print("[bold red]❌ Failed to update credential.[/bold red]")
        pause_prompt("Press Enter to continue...")


def _handle_reveal_flow(creds: list) -> None:
    """Prompt user to select a credential and explicitly confirm before revealing plaintext password."""
    choices = [f"{c['site_name']} ({c['username']})" for c in creds]
    choices.append("Cancel")

    selected = questionary.select("Select credential to reveal:", choices=choices).ask()
    if selected is None or selected == "Cancel":
        return

    idx = choices.index(selected)
    chosen_cred = creds[idx]
    site = chosen_cred["site_name"]
    user = chosen_cred["username"]

    confirm = questionary.confirm(f"Reveal password for '{site}' ({user})?").ask()
    if confirm:
        raw_pass = excel_storage.get_unmasked_password(site, user)
        if raw_pass:
            console.print(f"\n[bold bright_green]Password for {site}:[/bold bright_green] {raw_pass}\n")
            if questionary.confirm("Copy to clipboard?").ask():
                _, msg = copy_to_clipboard(raw_pass)
                console.print(f"[bold green]{msg}[/bold green]")
        else:
            console.print("[red]Password not found.[/red]")
        pause_prompt("Press Enter to continue...")


def _handle_delete_flow(creds: list) -> None:
    """Prompt user to select a credential and explicitly confirm deletion."""
    choices = [f"{c['site_name']} ({c['username']})" for c in creds]
    choices.append("Cancel")

    selected = questionary.select("Select credential to delete:", choices=choices).ask()
    if selected is None or selected == "Cancel":
        return

    idx = choices.index(selected)
    chosen_cred = creds[idx]
    site = chosen_cred["site_name"]
    user = chosen_cred["username"]

    confirm = questionary.confirm(f"Delete '{site}' / '{user}'?").ask()
    if confirm:
        success = excel_storage.delete_credential(site, user)
        if success:
            console.print(f"\n[bold green]✓ Deleted credential for '{site}'.[/bold green]\n")
        else:
            console.print(f"\n[bold red]Failed to delete credential.[/bold red]\n")
        pause_prompt("Press Enter to continue...")


def handle_saved_credentials_flow() -> None:
    """View, reveal, or delete saved credentials workflow."""
    while True:
        console.clear()
        display_header()
        console.print("[bold cyan]Saved Credentials[/bold cyan]\n")

        creds = excel_storage.get_all_credentials(mask_passwords=True)

        if not creds:
            console.print("[yellow]No saved credentials found in passwords.xlsx.[/yellow]\n")
            pause_prompt("Press Enter to return to menu...")
            break

        render_credentials_table(creds)

        action = questionary.select(
            "Select an option:",
            choices=[
                "🔓 Reveal Password",
                "🗑️ Delete Credential",
                "↩ Back to Main Menu",
            ],
        ).ask()

        if action is None or action == "↩ Back to Main Menu":
            break

        if action == "🔓 Reveal Password":
            _handle_reveal_flow(creds)
        elif action == "🗑️ Delete Credential":
            _handle_delete_flow(creds)


def _handle_security_audit_flow() -> None:
    """Run security audit on vault credentials and display health report."""
    console.clear()
    display_header()
    console.print("[bold cyan]🛡️ Vault Security Audit & Health Check[/bold cyan]\n")

    unmasked = excel_storage.get_all_credentials(mask_passwords=False)
    if not unmasked:
        console.print("[yellow]Vault is empty. Add credentials to run security audit.[/yellow]\n")
        pause_prompt("Press Enter to return...")
        return

    audit_data = audit_vault(unmasked)
    display_audit_report(audit_data)
    pause_prompt("Press Enter to return...")


def _handle_filter_category_flow() -> None:
    """Filter saved credentials by category with yellow framed menu."""
    from passbox.ui.app import select_floating_card_menu

    all_creds = excel_storage.get_all_credentials(mask_passwords=True)
    if not all_creds:
        console.clear()
        display_header()
        console.print("[yellow]Vault is empty.[/yellow]\n")
        pause_prompt("Press Enter to return...")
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
    console.clear()
    display_header()
    console.print(f"\n[bold green]Found {len(filtered)} credential(s) in category '{selected_cat}':[/bold green]\n")
    render_credentials_table(filtered)
    pause_prompt("Press Enter to return...")


def _handle_export_backup_flow() -> None:
    """Export vault credentials to JSON or CSV backup with yellow framed menu."""
    from passbox.ui.app import select_floating_card_menu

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

    console.clear()
    display_header()

    if export_choice == "json":
        success, msg, out_path = backup.export_vault_json()
    else:
        success, msg, out_path = backup.export_vault_csv()

    if success:
        console.print(f"\n[bold green]✓ {msg}[/bold green]")
        console.print(f"File Location: [bold white]{out_path}[/bold white]\n")
    else:
        console.print(f"\n[bold red]❌ {msg}[/bold red]\n")

    pause_prompt("Press Enter to return...")


def _handle_import_backup_flow() -> None:
    """Import & Restore credentials from a JSON or CSV backup file."""
    console.clear()
    display_header()
    console.print("[bold cyan]📥 Import / Restore Vault[/bold cyan]\n")

    raw_path = questionary.text("Enter path to backup file (.json or .csv):").ask()
    if not raw_path or not raw_path.strip():
        console.print("[yellow]Import cancelled: File path cannot be empty.[/yellow]\n")
        pause_prompt("Press Enter to return...")
        return

    clean_path = raw_path.strip().strip('"\'')
    file_p = Path(clean_path)

    success, msg, records = backup.parse_backup_file(file_p)
    if not success:
        console.print(f"\n[bold red]❌ {msg}[/bold red]\n")
        pause_prompt("Press Enter to return...")
        return

    if not records:
        console.print(f"\n[yellow]No valid credential records found in '{file_p.name}'.[/yellow]\n")
        pause_prompt("Press Enter to return...")
        return

    new_count = 0
    dup_count = 0
    duplicate_items = []

    for r in records:
        site = r.get("site_name", "NONE")
        user = r.get("username", "NONE")
        if excel_storage.check_duplicate(site, user):
            dup_count += 1
            duplicate_items.append(r)
        else:
            new_count += 1

    duplicate_strategy = "skip"
    individual_choices = {}

    if dup_count > 0:
        console.print(f"\n[bold yellow]⚠️ Found {dup_count} duplicate entry/entries matching existing vault records![/bold yellow]\n")
        strat_choice = questionary.select(
            "Conflict Resolution Strategy:",
            choices=[
                "Skip all duplicates",
                "Overwrite existing",
                "Prompt for each duplicate individually",
                "Cancel Import",
            ],
        ).ask()

        if strat_choice is None or strat_choice == "Cancel Import":
            console.print("[yellow]Import cancelled by user.[/yellow]\n")
            pause_prompt("Press Enter to return...")
            return

        if strat_choice == "Skip all duplicates":
            duplicate_strategy = "skip"
        elif strat_choice == "Overwrite existing":
            duplicate_strategy = "overwrite"
        elif strat_choice == "Prompt for each duplicate individually":
            duplicate_strategy = "individual"
            for dup in duplicate_items:
                site = dup.get("site_name", "NONE")
                user = dup.get("username", "NONE")
                choice = questionary.select(
                    f"Duplicate entry '{site}' ({user}):",
                    choices=["Overwrite", "Skip"],
                ).ask()
                key = (site.strip().lower(), user.strip().lower())
                individual_choices[key] = "overwrite" if choice == "Overwrite" else "skip"

    display_import_summary_card(
        file_name=file_p.name,
        total_records=len(records),
        new_count=new_count,
        dup_count=dup_count,
        strategy=duplicate_strategy,
    )

    confirm = questionary.confirm(f"Proceed with importing {len(records)} credential(s) into your Vault? (y/n)").ask()
    if not confirm:
        console.print("[yellow]Import operation cancelled.[/yellow]\n")
        pause_prompt("Press Enter to return...")
        return

    added, updated, skipped = backup.import_vault_records(
        records=records,
        duplicate_strategy=duplicate_strategy,
        individual_choices=individual_choices,
    )

    console.print(
        f"\n[bold green]✓ Vault Import Completed Successfully![/bold green]\n"
        f" • Added (New): [bold white]{added}[/bold white]\n"
        f" • Updated (Overwritten): [bold white]{updated}[/bold white]\n"
        f" • Skipped: [bold white]{skipped}[/bold white]\n"
    )
    pause_prompt("Press Enter to continue...")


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
    """Prompt user to verify current master password and set a new master password."""
    console.print("\n[bold cyan]Change Master Password[/bold cyan]\n")

    current_pwd = questionary.password("Enter Current Master Password:").ask()
    if current_pwd is None:
        return

    if not auth.verify_master_password(current_pwd):
        console.print("[bold red]❌ Incorrect current master password.[/bold red]")
        pause_prompt("Press Enter to return...")
        return

    new_pwd1 = questionary.password("Enter New Master Password:").ask()
    if not new_pwd1 or not new_pwd1.strip():
        console.print("[yellow]Change cancelled: New master password cannot be empty.[/yellow]")
        pause_prompt("Press Enter to return...")
        return

    new_pwd2 = questionary.password("Confirm New Master Password:").ask()
    if new_pwd1 != new_pwd2:
        console.print("[bold red]❌ New master passwords do not match.[/bold red]")
        pause_prompt("Press Enter to return...")
        return

    success, msg = auth.change_master_password(current_pwd, new_pwd1)
    if success:
        console.print(f"\n[bold green]{msg}[/bold green]")
    else:
        console.print(f"\n[bold red]{msg}[/bold red]")
    pause_prompt("Press Enter to continue...")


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
                console.clear()
                display_header()
                console.print(f"\n[bold green]Found {len(filtered)} credential(s) in category '{payload}':[/bold green]\n")
                render_credentials_table(filtered)
                pause_prompt("Press Enter to return...")

            elif action == "export_json":
                console.clear()
                display_header()
                success, msg, out_path = backup.export_vault_json()
                if success:
                    console.print(f"\n[bold green]✓ {msg}[/bold green]")
                    console.print(f"File Location: [bold white]{out_path}[/bold white]\n")
                else:
                    console.print(f"\n[bold red]❌ {msg}[/bold red]\n")
                pause_prompt("Press Enter to return...")

            elif action == "export_csv":
                console.clear()
                display_header()
                success, msg, out_path = backup.export_vault_csv()
                if success:
                    console.print(f"\n[bold green]✓ {msg}[/bold green]")
                    console.print(f"File Location: [bold white]{out_path}[/bold white]\n")
                else:
                    console.print(f"\n[bold red]❌ {msg}[/bold red]\n")
                pause_prompt("Press Enter to return...")

            elif action == "import_vault":
                _handle_import_backup_flow()

            elif action == "change_password":
                _handle_change_master_password_flow()

    except (KeyboardInterrupt, EOFError):
        console.print("\n\n[bold yellow]Exiting PassBox. Goodbye! 👋[/bold yellow]\n")
        sys.exit(0)


