"""
Terminal User Interface (UI) module for PassBox.

Provides an interactive menu driven terminal UI using `rich` for output formatting
and `questionary` for interactive prompts, with graceful handling of Ctrl+C (KeyboardInterrupt).
"""

import os
import sys
from typing import Optional, List, Dict, Tuple, Any
from rich import box
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich.align import Align
from rich.live import Live
import questionary

from passbox.generator import generate_password, PRESETS, STANDARD_SYMBOLS, BANK_SAFE_SYMBOLS, SYMBOL_CHARS
from passbox.strength import evaluate_password_strength
from passbox.clipboard import copy_to_clipboard
from passbox.audit import audit_vault
from passbox import excel_storage
from passbox import config
from passbox import auth
from passbox import backup
from passbox.ui.theme import console
from passbox.ui.formatters import (
    display_header,
    display_password_box,
    display_strength_info,
    display_credential_preview_card,
    display_full_credential_details,
    render_credentials_table as _render_credentials_table,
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

# Ensure UTF-8 output encoding for terminal on Windows platforms
if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

# Initialize Rich console instance
console = Console()


def _get_key() -> str:
    """Read a single keypress in a cross-platform manner."""
    if os.name == "nt":
        import msvcrt
        ch = msvcrt.getch()
        if ch in (b"\x00", b"\xe0"):
            ch2 = msvcrt.getch()
            if ch2 == b"K":  # Left arrow
                return "LEFT"
            elif ch2 == b"M":  # Right arrow
                return "RIGHT"
            elif ch2 == b"H":  # Up arrow
                return "UP"
            elif ch2 == b"P":  # Down arrow
                return "DOWN"
        elif ch in (b"\r", b"\n"):
            return "ENTER"
        elif ch == b"\x03":  # Ctrl+C
            raise KeyboardInterrupt
        elif ch == b"\x1b":  # ESC
            return "ESC"
        char_str = ch.decode("utf-8", errors="ignore")
        if char_str in ("a", "A", "-"):
            return "LEFT"
        elif char_str in ("d", "D", "+", "="):
            return "RIGHT"
        return char_str
    else:
        import tty
        import termios
        fd = sys.stdin.fileno()
        old_settings = termios.tcgetattr(fd)
        try:
            tty.setraw(sys.stdin.fileno())
            ch = sys.stdin.read(1)
            if ch == "\x1b":
                ch2 = sys.stdin.read(2)
                if ch2 in ("[D", "OD"):
                    return "LEFT"
                elif ch2 in ("[C", "OC"):
                    return "RIGHT"
                elif ch2 in ("[A", "OA"):
                    return "UP"
                elif ch2 in ("[B", "OB"):
                    return "DOWN"
                return "ESC"
            elif ch in ("\r", "\n"):
                return "ENTER"
            elif ch == "\x03":
                raise KeyboardInterrupt
            elif ch in ("a", "A", "-"):
                return "LEFT"
            elif ch in ("d", "D", "+", "="):
                return "RIGHT"
            return ch
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)


def interactive_strength_selector(default_idx: int = 2) -> dict:
    """
    Display an interactive horizontal strength selector.

    Steps:
      0: Low    (Lowercase + Numbers)
      1: Medium (Uppercase + Lowercase + Numbers)
      2: High   (Uppercase + Lowercase + Numbers + Symbols) [Default]
    """
    current_idx = default_idx

    steps = [
        {
            "name": "Low",
            "desc": "Lowercase (a-z) + Numbers (0-9)",
            "include_lowercase": True,
            "include_uppercase": False,
            "include_numbers": True,
            "include_symbols": False,
        },
        {
            "name": "Medium",
            "desc": "Uppercase (A-Z) + Lowercase (a-z) + Numbers (0-9)",
            "include_lowercase": True,
            "include_uppercase": True,
            "include_numbers": True,
            "include_symbols": False,
        },
        {
            "name": "High",
            "desc": "Uppercase + Lowercase + Numbers + Symbols (!@#$)",
            "include_lowercase": True,
            "include_uppercase": True,
            "include_numbers": True,
            "include_symbols": True,
        },
    ]

    def _render_strength_panel(idx: int) -> Panel:
        labels = []
        for i, step in enumerate(steps):
            if i == idx:
                labels.append(f"[bold green][ ● {step['name']} ][/bold green]")
            else:
                labels.append(f"[dim][ {step['name']} ][/dim]")

        selector_bar = " ── ".join(labels)
        current_desc = steps[idx]["desc"]

        full_markup = (
            f"[bold cyan]Strength:[/bold cyan] {selector_bar}\n\n"
            f"[yellow]Character Composition:[/yellow] [bold white]{current_desc}[/bold white]\n\n"
            f"[italic dim cyan]Use ← / → Arrow keys to select strength, Enter to confirm.[/italic dim cyan]"
        )

        return Panel(
            Align.center(full_markup),
            title="SELECT PASSWORD STRENGTH",
            border_style="cyan",
            padding=(1, 2),
        )

    # Use rich.live.Live for smooth in-place rendering without duplicate lines
    with Live(_render_strength_panel(current_idx), console=console, transient=True, auto_refresh=False) as live:
        while True:
            live.update(_render_strength_panel(current_idx), refresh=True)
            try:
                key = _get_key()
            except Exception:
                break

            if key == "LEFT":
                current_idx = max(0, current_idx - 1)
            elif key == "RIGHT":
                current_idx = min(len(steps) - 1, current_idx + 1)
            elif key in ("ENTER", "ESC"):
                break

    return steps[current_idx]


def interactive_length_slider(min_val: int = 6, max_val: int = 64, default_val: int = 12) -> int:
    """
    Display an interactive horizontal slider for selecting password length.

    Allows user to slide left/right with Left/Right Arrow keys, and press Enter to confirm.
    """
    current_val = default_val

    def _render_slider_panel(val: int) -> Panel:
        fraction = (val - min_val) / (max_val - min_val)
        bar_len = 30
        pos = int(fraction * (bar_len - 1))
        pos = max(0, min(bar_len - 1, pos))
        left_track = "─" * pos
        right_track = "─" * (bar_len - 1 - pos)

        text = Text()
        text.append("Length: ", style="bold cyan")
        text.append(f"[ {val:2d} ] ", style="bold yellow")
        text.append(left_track, style="cyan")
        text.append("●", style="bold green")
        text.append(right_track, style="dim white")
        text.append(f" (Min: {min_val}, Max: {max_val})\n\n", style="dim white")
        text.append("Use ← / → Arrow keys to adjust length, Enter to confirm.", style="italic dim cyan")

        return Panel(
            Align.center(text),
            title="SELECT PASSWORD LENGTH",
            border_style="cyan",
            padding=(1, 2),
        )

    # Use rich.live.Live for smooth in-place rendering without duplicate lines
    with Live(_render_slider_panel(current_val), console=console, transient=True, auto_refresh=False) as live:
        while True:
            live.update(_render_slider_panel(current_val), refresh=True)
            try:
                key = _get_key()
            except Exception:
                break

            if key == "LEFT":
                current_val = max(min_val, current_val - 1)
            elif key == "RIGHT":
                current_val = min(max_val, current_val + 1)
            elif key == "UP":
                current_val = min(max_val, current_val + 5)
            elif key == "DOWN":
                current_val = max(min_val, current_val - 5)
            elif key in ("ENTER", "ESC"):
                break

    return current_val


def interactive_pin_slider(default_len: int = 4) -> int:
    """
    Display an interactive horizontal selector for PIN length (4, 6, or 8 digits).

    Allows user to slide left/right with Left/Right Arrow keys, and press Enter to confirm.
    """
    options = [4, 6, 8]
    current_idx = options.index(default_len) if default_len in options else 0

    def _render_pin_panel(idx: int) -> Panel:
        labels = []
        for i, val in enumerate(options):
            if i == idx:
                labels.append(f"[bold green][ ● {val} Digits ][/bold green]")
            else:
                labels.append(f"[dim][ {val} Digits ][/dim]")

        selector_bar = " ── ".join(labels)
        current_val = options[idx]

        full_markup = (
            f"[bold cyan]PIN Length:[/bold cyan] {selector_bar}\n\n"
            f"[yellow]PIN Type:[/yellow] [bold white]{current_val}-Digit Numeric PIN (0-9)[/bold white]\n\n"
            f"[italic dim cyan]Use ← / → Arrow keys to select length, Enter to confirm.[/italic dim cyan]"
        )

        return Panel(
            Align.center(full_markup),
            title="SELECT PIN LENGTH",
            border_style="cyan",
            padding=(1, 2),
        )

    # Use rich.live.Live for smooth in-place rendering without duplicate lines
    with Live(_render_pin_panel(current_idx), console=console, transient=True, auto_refresh=False) as live:
        while True:
            live.update(_render_pin_panel(current_idx), refresh=True)
            try:
                key = _get_key()
            except Exception:
                break

            if key == "LEFT":
                current_idx = max(0, current_idx - 1)
            elif key == "RIGHT":
                current_idx = min(len(options) - 1, current_idx + 1)
            elif key in ("ENTER", "ESC"):
                break

    return options[current_idx]


def _pause(message: str = "Press Enter to continue...") -> None:
    """Pause execution until user presses Enter."""
    try:
        input(f"\n{message}")
    except (KeyboardInterrupt, EOFError):
        pass


    console.print()


def handle_generate_flow(custom_length: Optional[int] = None) -> None:
    """
    Interactive password generation workflow supporting presets and custom builds.

    Args:
        custom_length (Optional[int]): Pre-specified password length from CLI argument.
    """
    # If custom_length was passed directly from CLI, skip preset selection
    if custom_length is not None:
        gen_params = {
            "length": custom_length,
            "include_lowercase": True,
            "include_uppercase": True,
            "include_numbers": True,
            "include_symbols": True,
            "symbols_set": None,
        }
    else:
        # 1. Entry Point Presets Menu
        preset_choice = questionary.select(
            "Select Password Type:",
            choices=[
                "🛠️ Create My Own",
                "🌐 Social Media",
                "🏦 Banking & Financial",
                "📧 Work & Email",
                "💳 ATM / UPI / Other PINs",
                "💻 Device",
            ],
        ).ask()

        # Exit flow if user cancelled prompt
        if preset_choice is None:
            return

        if preset_choice == "🛠️ Create My Own":
            # 2. Custom Flow Prompts: Interactive Horizontal Strength Selector
            strength_config = interactive_strength_selector(default_idx=2)

            # 3. Custom Flow Prompts: Interactive Horizontal Slider
            selected_length = interactive_length_slider(min_val=6, max_val=64, default_val=12)

            gen_params = {
                "length": selected_length,
                "include_lowercase": strength_config["include_lowercase"],
                "include_uppercase": strength_config["include_uppercase"],
                "include_numbers": strength_config["include_numbers"],
                "include_symbols": strength_config["include_symbols"],
                "symbols_set": None,
            }
        elif preset_choice == "💳 ATM / UPI / Other PINs":
            set_session_category("ATM / UPI PIN")
            pin_length = interactive_pin_slider(default_len=4)
            gen_params = {
                "length": pin_length,
                "include_lowercase": False,
                "include_uppercase": False,
                "include_numbers": True,
                "include_symbols": False,
                "symbols_set": None,
            }
        elif preset_choice in PRESETS:
            preset = PRESETS[preset_choice]
            clean_cat = preset_choice.replace("🌐 ", "").replace("🏦 ", "").replace("📧 ", "").replace("💳 ", "").replace("💻 ", "").strip()
            set_session_category(clean_cat)
            gen_params = {
                "length": preset["length"],
                "include_lowercase": preset["include_lowercase"],
                "include_uppercase": preset["include_uppercase"],
                "include_numbers": preset["include_numbers"],
                "include_symbols": preset["include_symbols"],
                "symbols_set": preset["symbols_set"],
            }
        else:
            return

    # Generation loop using selected parameters
    while True:
        password = generate_password(
            length=gen_params["length"],
            include_lowercase=gen_params["include_lowercase"],
            include_uppercase=gen_params["include_uppercase"],
            include_numbers=gen_params["include_numbers"],
            include_symbols=gen_params["include_symbols"],
            symbols_set=gen_params["symbols_set"],
        )
        strength_info = evaluate_password_strength(password)

        console.clear()
        display_header()
        display_password_box(password)
        display_strength_info(strength_info)

        # Actions menu
        action = questionary.select(
            "Select an action:",
            choices=[
                "📋 Copy to Clipboard",
                "🔄 Generate Again",
                "💾 Save Credential",
                "↩ Back to Main Menu",
            ],
        ).ask()

        if action is None or action == "↩ Back to Main Menu":
            break

        if action == "📋 Copy to Clipboard":
            success, msg = copy_to_clipboard(password)
            if success:
                console.print(f"[bold green]{msg}[/bold green]")
            else:
                console.print(f"[bold red]{msg}[/bold red]")
            _pause("Press Enter to continue...")

        elif action == "🔄 Generate Again":
            # Re-generate password with the exact same selected configuration
            continue

        elif action == "💾 Save Credential":
            _prompt_and_save_credential(password)
            break





def _generate_password_prompt_helper() -> str:
    """Prompt user to select a password preset/build and return generated password."""
    gen_preset = questionary.select(
        "Select password type to generate:",
        choices=[
            "🌐 Social Media (16 chars)",
            "🏦 Banking & Financial (14 chars)",
            "📧 Work & Email (20 chars)",
            "💳 ATM / UPI / Other PINs (4/6/8 digits)",
            "💻 Device (12 chars)",
            "🛠️ Build Custom",
        ],
    ).ask()

    if gen_preset is None:
        return "NONE"

    if "Social Media" in gen_preset:
        set_session_category("Social Media")
        return generate_password(length=16, symbols_set=STANDARD_SYMBOLS)
    elif "Banking" in gen_preset:
        set_session_category("Banking & Financial")
        return generate_password(length=14, symbols_set=BANK_SAFE_SYMBOLS)
    elif "Work" in gen_preset:
        set_session_category("Work & Email")
        return generate_password(length=20, symbols_set=SYMBOL_CHARS)
    elif "PINs" in gen_preset:
        set_session_category("ATM / UPI PIN")
        pin_len = interactive_pin_slider(default_len=4)
        return generate_password(length=pin_len, include_lowercase=False, include_uppercase=False, include_numbers=True, include_symbols=False)
    elif "Device" in gen_preset:
        set_session_category("Device")
        return generate_password(length=12, include_symbols=False)
    elif "Build Custom" in gen_preset:
        strength_cfg = interactive_strength_selector(default_idx=2)
        sel_len = interactive_length_slider(min_val=6, max_val=64, default_val=12)
        return generate_password(
            length=sel_len,
            include_lowercase=strength_cfg["include_lowercase"],
            include_uppercase=strength_cfg["include_uppercase"],
            include_numbers=strength_cfg["include_numbers"],
            include_symbols=strength_cfg["include_symbols"],
        )
    return "NONE"


def _prompt_and_save_credential(
    password: str = "NONE",
    pre_site_name: Optional[str] = None,
    pre_username: Optional[str] = None,
) -> None:
    """Wrapper to launch _handle_add_new_credential_flow carrying generated password forward."""
    _handle_add_new_credential_flow(carried_password=password)


def handle_vault_flow() -> None:
    """Interactive PassBox Vault workflow (Save, View, Audit, Export & Import)."""
    while True:
        console.clear()
        display_header()
        console.print("[bold cyan]🔐 PassBox Vault Manager[/bold cyan]\n")

        sub_choice = questionary.select(
            "Select a Vault option:",
            choices=[
                "➕ Add / Save New Credential",
                "👁️ View & Search Vault",
                "🛡️ Security Audit & Health Check",
                "📁 Filter Vault by Category",
                "💾 Export Vault Backup",
                "📥 Import / Restore Vault",
                "🔙 Back to Main Menu",
            ],
        ).ask()

        if sub_choice is None or sub_choice == "🔙 Back to Main Menu":
            break

        if sub_choice == "➕ Add / Save New Credential":
            _handle_add_new_credential_flow()
        elif sub_choice == "👁️ View & Search Vault":
            _handle_view_search_vault_flow()
        elif sub_choice == "🛡️ Security Audit & Health Check":
            _handle_security_audit_flow()
        elif sub_choice == "📁 Filter Vault by Category":
            _handle_filter_category_flow()
        elif sub_choice == "💾 Export Vault Backup":
            _handle_export_backup_flow()
        elif sub_choice == "📥 Import / Restore Vault":
            _handle_import_backup_flow()


def _handle_import_backup_flow() -> None:
    """Import & Restore credentials from a JSON or CSV backup file."""
    console.clear()
    display_header()
    console.print("[bold cyan]📥 Import / Restore Vault[/bold cyan]\n")

    raw_path = questionary.text("Enter path to backup file (.json or .csv):").ask()
    if not raw_path or not raw_path.strip():
        console.print("[yellow]Import cancelled: File path cannot be empty.[/yellow]\n")
        _pause("Press Enter to return...")
        return

    clean_path = raw_path.strip().strip('"\'')
    file_p = Path(clean_path)

    # Validate file existence and parse records
    success, msg, records = backup.parse_backup_file(file_p)
    if not success:
        console.print(f"\n[bold red]❌ {msg}[/bold red]\n")
        _pause("Press Enter to return...")
        return

    if not records:
        console.print(f"\n[yellow]No valid credential records found in '{file_p.name}'.[/yellow]\n")
        _pause("Press Enter to return...")
        return

    # Count duplicates vs new entries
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
            _pause("Press Enter to return...")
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

    # Display Import Summary Preview Card
    table = Table(show_header=False, box=box.ROUNDED, border_style="cyan")
    table.add_column("Property", style="bold yellow", width=26)
    table.add_column("Details", style="bold white")

    table.add_row("Backup File", file_p.name)
    table.add_row("Total Records in File", str(len(records)))
    table.add_row("New Credentials to Add", str(new_count))
    table.add_row("Conflicting / Duplicates Found", str(dup_count))
    table.add_row("Conflict Strategy Selected", duplicate_strategy.capitalize())

    panel = Panel(table, title="📥 VAULT IMPORT PREVIEW SUMMARY", border_style="cyan", padding=(1, 2))
    console.print()
    console.print(panel)
    console.print()

    # Confirmation Prompt
    confirm = questionary.confirm(f"Proceed with importing {len(records)} credential(s) into your Vault? (y/n)").ask()
    if not confirm:
        console.print("[yellow]Import operation cancelled.[/yellow]\n")
        _pause("Press Enter to return...")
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
    _pause("Press Enter to continue...")


def _handle_security_audit_flow() -> None:
    """Run security audit on vault credentials and display health report."""
    console.clear()
    display_header()
    console.print("[bold cyan]🛡️ Vault Security Audit & Health Check[/bold cyan]\n")

    unmasked = excel_storage.get_all_credentials(mask_passwords=False)
    if not unmasked:
        console.print("[yellow]Vault is empty. Add credentials to run security audit.[/yellow]\n")
        _pause("Press Enter to return...")
        return

    audit_data = audit_vault(unmasked)
    score = audit_data["security_score"]
    grade = audit_data["grade"]

    if grade in ["A+", "A"]:
        grade_style = "bold bright_green"
    elif grade == "B":
        grade_style = "bold green"
    elif grade == "C":
        grade_style = "bold yellow"
    else:
        grade_style = "bold red"

    # Summary Panel
    summary_text = (
        f"Security Health Score: [{grade_style}]{score}/100[/{grade_style}]  |  "
        f"Grade: [{grade_style}]{grade}[/{grade_style}]\n"
        f"Total Logins: [bold white]{audit_data['total_credentials']}[/bold white]  |  "
        f"Reused Passwords: [bold red]{audit_data['reused_count']}[/bold red]  |  "
        f"Weak Passwords: [bold yellow]{audit_data['weak_count']}[/bold yellow]  |  "
        f"Missing Passwords: [bold magenta]{audit_data['missing_count']}[/bold magenta]"
    )
    console.print(Panel(Align.center(summary_text), title="VAULT SECURITY AUDIT", border_style="cyan"))
    console.print()

    # Detailed issues table if any issues were detected
    if audit_data["issues"]:
        table = Table(title="Flagged Security Risks", show_header=True, header_style="bold red")
        table.add_column("Service / App", style="bold cyan")
        table.add_column("Username / Email", style="yellow")
        table.add_column("Detected Issues & Recommendations", style="bold red")

        for item in audit_data["issues"]:
            issue_str = " • " + "\n • ".join(item["issues"])
            table.add_row(item["site_name"], item["username"], issue_str)

        console.print(table)
    else:
        console.print("[bold green]🎉 Excellent! No security risks or password reuse detected in your vault.[/bold green]\n")

    _pause("Press Enter to return...")


def _handle_filter_category_flow() -> None:
    """Filter saved credentials by category."""
    console.clear()
    display_header()
    console.print("[bold cyan]📁 Filter Vault by Category[/bold cyan]\n")

    all_creds = excel_storage.get_all_credentials(mask_passwords=True)
    if not all_creds:
        console.print("[yellow]Vault is empty.[/yellow]\n")
        _pause("Press Enter to return...")
        return

    # Extract unique categories
    categories = sorted(list({c.get("category", "NONE") for c in all_creds if c.get("category")}))
    if not categories:
        categories = ["NONE"]

    selected_cat = questionary.select(
        "Select Category to Filter:",
        choices=categories + ["Back"],
    ).ask()

    if selected_cat is None or selected_cat == "Back":
        return

    filtered = [c for c in all_creds if c.get("category", "NONE") == selected_cat]
    console.print(f"\n[bold green]Found {len(filtered)} credential(s) in category '{selected_cat}':[/bold green]\n")
    _render_credentials_table(filtered)
    _pause("Press Enter to return...")


def _handle_export_backup_flow() -> None:
    """Export vault credentials to JSON or CSV backup."""
    console.clear()
    display_header()
    console.print("[bold cyan]💾 Export Vault Backup[/bold cyan]\n")

    export_type = questionary.select(
        "Select Export Format:",
        choices=[
            "📄 JSON Backup (.json)",
            "📊 CSV Spreadsheet (.csv)",
            "Cancel",
        ],
    ).ask()

    if export_type is None or export_type == "Cancel":
        return

    if "JSON" in export_type:
        success, msg, out_path = backup.export_vault_json()
    else:
        success, msg, out_path = backup.export_vault_csv()

    if success:
        console.print(f"\n[bold green]✓ {msg}[/bold green]")
        console.print(f"File Location: [bold white]{out_path}[/bold white]\n")
    else:
        console.print(f"\n[bold red]❌ {msg}[/bold red]\n")

    _pause("Press Enter to return...")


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

    # 1. Service / App Name (Optional)
    raw_site = questionary.text(
        "Service / App Name (Optional - press Enter to set as NONE):"
    ).ask()
    if raw_site is None:
        return
    site_name = raw_site.strip() if raw_site.strip() else "NONE"

    # 2. Username / Email (Optional)
    raw_user = questionary.text(
        "Username / Email (Optional - press Enter to set as NONE):"
    ).ask()
    if raw_user is None:
        return
    username = raw_user.strip() if raw_user.strip() else "NONE"

    # 3. Smart Category Selection (Optional)
    session_cat = get_session_category()
    category = "NONE"
    if session_cat:
        use_session_cat = questionary.confirm(
            f"Use pre-filled session category '{session_cat}'? (y/n)"
        ).ask()
        if use_session_cat:
            category = session_cat

    if category == "NONE":
        cat_choice = questionary.select(
            "Category (Optional):",
            choices=[
                "🌐 Social Media",
                "🏦 Banking & Financial",
                "📧 Work & Email",
                "💳 ATM / UPI / Other PINs",
                "💻 Device",
                "📁 Other / Personal",
                "None / Skip",
            ],
        ).ask()

        if cat_choice and cat_choice != "None / Skip":
            clean_cat = cat_choice.replace("🌐 ", "").replace("🏦 ", "").replace("📧 ", "").replace("💳 ", "").replace("💻 ", "").replace("📁 ", "").strip()
            category = clean_cat
            set_session_category(category)

    # 4. Password Selection (Optional)
    password = "NONE"
    if carried_password and carried_password != "NONE":
        pass_action = questionary.select(
            f"Password Option (Carried Password: {carried_password}):",
            choices=[
                "✅ Keep Carried Password",
                "🎲 Generate New Password",
                "✍️ Type My Own Password",
                "Skip (Set as NONE)",
            ],
        ).ask()

        if pass_action is None:
            return

        if pass_action == "✅ Keep Carried Password":
            password = carried_password
        elif pass_action == "🎲 Generate New Password":
            password = _generate_password_prompt_helper()
        elif pass_action == "✍️ Type My Own Password":
            raw_p = questionary.password("Enter Password (Optional - press Enter to set as NONE):").ask()
            password = raw_p.strip() if raw_p and raw_p.strip() else "NONE"
        else:
            password = "NONE"
    else:
        pass_action = questionary.select(
            "Set Password (Optional):",
            choices=[
                "🎲 Generate Secure Password",
                "✍️ Type My Own Password",
                "Skip (Set as NONE)",
            ],
        ).ask()

        if pass_action is None:
            return

        if pass_action == "🎲 Generate Secure Password":
            password = _generate_password_prompt_helper()
        elif pass_action == "✍️ Type My Own Password":
            raw_p = questionary.password("Enter Password (Optional - press Enter to set as NONE):").ask()
            password = raw_p.strip() if raw_p and raw_p.strip() else "NONE"
        else:
            password = "NONE"

    # 5. Notes / Remarks (Optional)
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

    # 7. Ask Confirmation before writing to vault
    confirm_save = questionary.confirm("Save to Vault? (y/n)").ask()
    if not confirm_save:
        console.print("[yellow]Save operation cancelled.[/yellow]")
        _pause("Press Enter to return...")
        return

    # Duplicate check & Save to Excel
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
            _pause("Press Enter to continue...")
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

    # 8. Offer option to copy password to clipboard if password exists
    if password and password != "NONE":
        if questionary.confirm("Copy password to clipboard? (y/n)").ask():
            _, msg = copy_to_clipboard(password)
            console.print(f"[bold green]{msg}[/bold green]")

    _pause("Press Enter to continue...")


def _handle_view_search_vault_flow() -> None:
    """View and search saved vault credentials with reveal and delete actions."""
    while True:
        console.clear()
        display_header()
        console.print("[bold cyan]👁️ View & Search Vault[/bold cyan]\n")

        creds = excel_storage.get_all_credentials(mask_passwords=True)

        if not creds:
            console.print("[yellow]No saved credentials found in passwords.xlsx.[/yellow]\n")
            _pause("Press Enter to return...")
            break

        _render_credentials_table(creds)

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


def handle_check_strength_flow() -> None:
    """Interactive password strength checking workflow."""
    console.clear()
    display_header()
    console.print("[bold cyan]Password Strength Checker[/bold cyan]\n")

    user_pass = questionary.password("Enter or paste password to evaluate:").ask()
    if not user_pass:
        return

    strength_info = evaluate_password_strength(user_pass)
    console.print()
    display_strength_info(strength_info)

    # Detailed checklist breakdown table
    details = strength_info["details"]
    table = Table(title="Composition Breakdown", show_header=True, header_style="bold blue")
    table.add_column("Criterion", style="dim")
    table.add_column("Result")

    table.add_row("Length", f"{details['length']} characters")
    table.add_row("Lowercase (a-z)", "✓ Yes" if details["has_lowercase"] else "✗ No")
    table.add_row("Uppercase (A-Z)", "✓ Yes" if details["has_uppercase"] else "✗ No")
    table.add_row("Numbers (0-9)", "✓ Yes" if details["has_numbers"] else "✗ No")
    table.add_row("Symbols (!@#$)", "✓ Yes" if details["has_symbols"] else "✗ No")

    console.print(table)
    console.print()
    _pause("Press Enter to return to menu...")


def handle_saved_credentials_flow() -> None:
    """View, reveal, or delete saved credentials workflow."""
    while True:
        console.clear()
        display_header()
        console.print("[bold cyan]Saved Credentials[/bold cyan]\n")

        creds = excel_storage.get_all_credentials(mask_passwords=True)

        if not creds:
            console.print("[yellow]No saved credentials found in passwords.xlsx.[/yellow]\n")
            _pause("Press Enter to return to menu...")
            break

        _render_credentials_table(creds)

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
        _render_credentials_table(results)

        # Interactive Result Actions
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

        # Extract index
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
            _pause("Press Enter to continue...")

        elif action == "👁️ View Full Details":
            raw_pwd = excel_storage.get_unmasked_password(site, user) or item.get("raw_password", "NONE")
            _display_full_credential_details(item, raw_pwd)
            _pause("Press Enter to continue...")

        elif action == "✏️ Edit Credential":
            _handle_edit_credential_flow(item)

        elif action == "🗑️ Delete Credential":
            if questionary.confirm(f"Are you sure you want to delete credential '{site}' ({user})?").ask():
                deleted = excel_storage.delete_credential(site, user)
                if deleted:
                    console.print(f"[bold green]✓ Credential '{site}' ({user}) deleted successfully.[/bold green]")
                else:
                    console.print(f"[bold red]❌ Failed to delete credential '{site}'.[/bold red]")
                _pause("Press Enter to continue...")


def _display_full_credential_details(item: dict, raw_pwd: str) -> None:
    """Display unmasked credential details in a formatted Rich Panel."""
    table = Table(show_header=False, box=box.ROUNDED, border_style="cyan")
    table.add_column("Field", style="bold yellow", width=20)
    table.add_column("Value", style="bold white")

    table.add_row("Service / App Name", item.get("site_name", "NONE"))
    table.add_row("Username / Email", item.get("username", "NONE"))
    table.add_row("Password (Unmasked)", raw_pwd if raw_pwd else "NONE")
    table.add_row("Category", item.get("category", "NONE"))
    table.add_row("Notes / Remarks", item.get("notes", "NONE"))
    table.add_row("Date Created", item.get("date_created", "Unknown"))
    table.add_row("Last Updated", item.get("last_updated", "Unknown"))

    panel = Panel(table, title=f"🔓 CREDENTIAL DETAILS - {item.get('site_name')}", border_style="cyan", padding=(1, 2))
    console.print()
    console.print(panel)


def _handle_edit_credential_flow(item: dict) -> None:
    """Interactively edit an existing credential entry."""
    console.print("\n[bold cyan]✏️ Edit Credential Details[/bold cyan]\n")

    old_site = item.get("site_name", "NONE")
    old_user = item.get("username", "NONE")
    old_pass = excel_storage.get_unmasked_password(old_site, old_user) or item.get("raw_password", "NONE")
    old_cat = item.get("category", "NONE")
    old_notes = item.get("notes", "NONE")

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
        _pause("Press Enter to continue...")


def _render_credentials_table(creds: list) -> None:
    """Render credentials list inside a Rich Table with masked passwords."""
    table = Table(title="PassBox Vault Logins", show_header=True, header_style="bold magenta")
    table.add_column("#", style="dim", width=4)
    table.add_column("Service / App", style="bold cyan")
    table.add_column("Username / Email", style="yellow")
    table.add_column("Password", style="green")
    table.add_column("Category", style="magenta")
    table.add_column("Notes", style="dim white")
    if creds and "match_score" in creds[0]:
        table.add_column("Relevance", style="bold yellow")
    table.add_column("Last Updated", style="dim")

    for idx, item in enumerate(creds, start=1):
        row_data = [
            str(idx),
            item["site_name"],
            item["username"],
            item["password"],
            item.get("category", "NONE"),
            item.get("notes", "NONE"),
        ]
        if "match_score" in item:
            row_data.append(f"{item['match_score']}%")
        row_data.append(item["last_updated"])
        table.add_row(*row_data)

    console.print(table)
    console.print()


def _handle_reveal_flow(creds: list) -> None:
    """Prompt user to select a credential and explicitly confirm before revealing plaintext password."""
    choices = [f"{c['site_name']} ({c['username']})" for c in creds]
    choices.append("Cancel")

    selected = questionary.select("Select credential to reveal:", choices=choices).ask()
    if selected is None or selected == "Cancel":
        return

    # Find chosen credential
    idx = choices.index(selected)
    chosen_cred = creds[idx]
    site = chosen_cred["site_name"]
    user = chosen_cred["username"]

    # Security requirement: Explicit user confirmation
    confirm = questionary.confirm(f"Reveal password for '{site}' ({user})?").ask()
    if confirm:
        raw_pass = excel_storage.get_unmasked_password(site, user)
        if raw_pass:
            console.print(f"\n[bold bright_green]Password for {site}:[/bold bright_green] {raw_pass}\n")
            # Offer copy option
            if questionary.confirm("Copy to clipboard?").ask():
                _, msg = copy_to_clipboard(raw_pass)
                console.print(f"[bold green]{msg}[/bold green]")
        else:
            console.print("[red]Password not found.[/red]")
        _pause("Press Enter to continue...")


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

    # Security requirement: Explicit user confirmation for deletion
    confirm = questionary.confirm(f"Delete '{site}' / '{user}'?").ask()
    if confirm:
        success = excel_storage.delete_credential(site, user)
        if success:
            console.print(f"\n[bold green]✓ Deleted credential for '{site}'.[/bold green]\n")
        else:
            console.print(f"\n[bold red]Failed to delete credential.[/bold red]\n")
        _pause("Press Enter to continue...")


def authenticate_user() -> bool:
    """
    Handle Master Password login and first-time setup workflows.

    First-Time Setup: If no master password exists, prompt user to create & confirm one.
    Login Prompt: Demand master password on launch with up to 3 attempts.

    Returns:
        bool: True if authentication is successful, False otherwise.
    """
    console.clear()
    display_header()

    # 1. First-Time Setup Workflow
    if not auth.is_master_password_set():
        console.print(
            Panel(
                "[bold yellow]First-Time Setup: Master Password Creation[/bold yellow]\n"
                "[dim]Please create a Master Password to protect your PassBox vault.[/dim]",
                border_style="yellow",
            )
        )
        console.print()

        while True:
            pwd1 = questionary.password("Create Master Password:").ask()
            if pwd1 is None:
                return False

            if not pwd1.strip():
                console.print("[bold red]Master password cannot be empty. Please try again.[/bold red]\n")
                continue

            pwd2 = questionary.password("Confirm Master Password:").ask()
            if pwd2 is None:
                return False

            if pwd1 != pwd2:
                console.print("[bold red]❌ Passwords do not match. Please try again.[/bold red]\n")
                continue

            # Save master password hash securely
            auth.set_master_password(pwd1)
            console.print("\n[bold green]✓ Master Password created successfully![/bold green]\n")
            _pause("Press Enter to access PassBox...")
            return True

    # 2. Login Prompt Workflow
    console.print(
        Panel(
            "[bold cyan]🔒 Master Password Authentication Required[/bold cyan]",
            border_style="cyan",
        )
    )
    console.print()

    attempts = 3
    while attempts > 0:
        entered_pwd = questionary.password(f"Enter Master Password ({attempts} attempt(s) left):").ask()
        if entered_pwd is None:
            return False

        if auth.verify_master_password(entered_pwd):
            return True
        else:
            attempts -= 1
            if attempts > 0:
                console.print(f"[bold red]❌ Incorrect Master Password. {attempts} attempt(s) remaining.[/bold red]\n")
            else:
                console.print("[bold red]⛔ Access Denied: Too many failed attempts.[/bold red]\n")
                return False

    return False


def handle_settings_flow() -> None:
    """Display system settings and allow master password change."""
    while True:
        console.clear()
        display_header()
        console.print("[bold cyan]PassBox Settings & Security[/bold cyan]\n")

        data_dir = config.get_data_dir()
        excel_path = config.get_excel_file_path()
        auth_path = config.get_auth_file_path()

        table = Table(show_header=False)
        table.add_column("Setting", style="bold")
        table.add_column("Value", style="cyan")

        table.add_row("Data Directory", str(data_dir))
        table.add_row("Storage File", str(excel_path))
        table.add_row("Auth File", str(auth_path))
        table.add_row("Default Password Length", str(config.DEFAULT_PASSWORD_LENGTH))
        table.add_row("File Security Permissions", "0600 (Owner Read/Write)")

        console.print(table)
        console.print()

        action = questionary.select(
            "Select a settings option:",
            choices=[
                "🔑 Change Master Password",
                "💾 Export Vault Backup",
                "📥 Import / Restore Vault",
                "↩ Back to Main Menu",
            ],
        ).ask()

        if action is None or action == "↩ Back to Main Menu":
            break

        if action == "🔑 Change Master Password":
            _handle_change_master_password_flow()
        elif action == "💾 Export Vault Backup":
            _handle_export_backup_flow()
        elif action == "📥 Import / Restore Vault":
            _handle_import_backup_flow()


def _handle_change_master_password_flow() -> None:
    """Prompt user to verify current master password and set a new master password."""
    console.print("\n[bold cyan]Change Master Password[/bold cyan]\n")

    current_pwd = questionary.password("Enter Current Master Password:").ask()
    if current_pwd is None:
        return

    if not auth.verify_master_password(current_pwd):
        console.print("[bold red]❌ Incorrect current master password.[/bold red]")
        _pause("Press Enter to return...")
        return

    new_pwd1 = questionary.password("Enter New Master Password:").ask()
    if not new_pwd1 or not new_pwd1.strip():
        console.print("[yellow]Change cancelled: New master password cannot be empty.[/yellow]")
        _pause("Press Enter to return...")
        return

    new_pwd2 = questionary.password("Confirm New Master Password:").ask()
    if new_pwd1 != new_pwd2:
        console.print("[bold red]❌ New master passwords do not match.[/bold red]")
        _pause("Press Enter to return...")
        return

    success, msg = auth.change_master_password(current_pwd, new_pwd1)
    if success:
        console.print(f"\n[bold green]{msg}[/bold green]")
    else:
        console.print(f"\n[bold red]{msg}[/bold red]")
    _pause("Press Enter to continue...")


def start_interactive_ui() -> None:
    """
    Main interactive loop for PassBox terminal application.

    Catches KeyboardInterrupt gracefully to allow smooth exit on Ctrl+C.
    """
    try:
        # Require Master Password Authentication (First-time setup or Login)
        if not authenticate_user():
            console.print("[dim]Exiting PassBox.[/dim]\n")
            sys.exit(0)

        while True:
            console.clear()
            display_header()

            # Main Menu options
            menu_choice = questionary.select(
                "Select an option:",
                choices=[
                    "1. Generate Password",
                    "2. Check Password Strength",
                    "3. 🔐 Vault (Save & View)",
                    "4. Settings",
                    "5. Exit",
                ],
            ).ask()

            # Exit cleanly if choice is 5 or None (e.g. ESC key)
            if menu_choice is None or "5. Exit" in menu_choice:
                console.print("\n[bold cyan]Thank you for using PassBox! 👋[/bold cyan]\n")
                sys.exit(0)

            if "1. Generate Password" in menu_choice:
                handle_generate_flow()
            elif "2. Check Password Strength" in menu_choice:
                handle_check_strength_flow()
            elif "3. 🔐 Vault" in menu_choice:
                handle_vault_flow()
            elif "4. Settings" in menu_choice:
                handle_settings_flow()

    except (KeyboardInterrupt, EOFError):
        # Intercept Ctrl+C gracefully without stack trace
        console.print("\n\n[bold yellow]Exiting PassBox. Goodbye! 👋[/bold yellow]\n")
        sys.exit(0)
