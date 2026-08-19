"""
UI Formatting & Presentation Module for PassBox (`passbox.ui.formatters`).

Contains visual formatting components, Rich tables, preview cards, headers,
and strength badge displays. All formatting uses tokens defined in `passbox.ui.theme`.

Connections:
  - Consumes theme tokens from `passbox.ui.theme`.
  - Used by `passbox.ui.flows` to render screens, tables, and summaries.
"""

from typing import List, Dict, Any
from rich import box
from rich.align import Align
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from passbox.ui.theme import (
    console,
    print_two_tone_banner,
    STYLE_RATING_WEAK,
    STYLE_RATING_MEDIUM,
    STYLE_RATING_STRONG,
    STYLE_RATING_VERY_STRONG,
)


def display_header() -> None:
    """Display the main application dual-tone Braille header banner."""
    print_two_tone_banner("PASSBOX", spacing=2)


def display_password_box(password: str) -> None:
    """
    Display generated password inside a stylized Rich Panel.

    Args:
        password (str): Plaintext password string to render.
    """
    pass_text = Text(password, style="bold bright_green")
    panel = Panel(
        Align.center(pass_text),
        title="GENERATED PASSWORD",
        title_align="center",
        border_style="green",
        padding=(1, 4),
    )
    console.print(panel)


def display_strength_info(strength_data: Dict[str, Any]) -> None:
    """
    Display password strength rating badge, score, and composition suggestions.

    Args:
        strength_data (Dict[str, Any]): Result dictionary from `evaluate_password_strength`.
    """
    rating = strength_data.get("rating", "WEAK")
    score = strength_data.get("score", 0)
    suggestions = strength_data.get("suggestions", [])

    if rating == "WEAK":
        style = STYLE_RATING_WEAK
    elif rating == "MEDIUM":
        style = STYLE_RATING_MEDIUM
    elif rating == "STRONG":
        style = STYLE_RATING_STRONG
    else:
        style = STYLE_RATING_VERY_STRONG

    badge_text = Text()
    badge_text.append("Password Strength: ")
    badge_text.append(rating, style=style)
    badge_text.append(f" (Score: {score}/100)")
    console.print(badge_text)

    if suggestions:
        console.print("[dim]Suggestions:[/dim]")
        for sugg in suggestions:
            console.print(f"  • [dim]{sugg}[/dim]")
    console.print()


def display_strength_breakdown_table(details: Dict[str, Any]) -> None:
    """
    Display detailed password composition criteria table.

    Args:
        details (Dict[str, Any]): Details breakdown from `evaluate_password_strength`.
    """
    table = Table(title="Composition Breakdown", show_header=True, header_style="bold blue")
    table.add_column("Criterion", style="dim")
    table.add_column("Result")

    table.add_row("Length", f"{details.get('length', 0)} characters")
    table.add_row("Lowercase (a-z)", "✓ Yes" if details.get("has_lowercase") else "✗ No")
    table.add_row("Uppercase (A-Z)", "✓ Yes" if details.get("has_uppercase") else "✗ No")
    table.add_row("Numbers (0-9)", "✓ Yes" if details.get("has_numbers") else "✗ No")
    table.add_row("Symbols (!@#$)", "✓ Yes" if details.get("has_symbols") else "✗ No")

    console.print(table)
    console.print()


def display_credential_preview_card(
    site_name: str, username: str, password: str, category: str, notes: str
) -> None:
    """
    Display formatted preview summary card before saving credential to storage.

    Args:
        site_name (str): Service or app name.
        username (str): Username or email address.
        password (str): Password string.
        category (str): Category classification.
        notes (str): Remarks or notes.
    """
    table = Table(show_header=False, box=box.ROUNDED, border_style="cyan")
    table.add_column("Field", style="bold yellow", width=22)
    table.add_column("Value", style="bold white")

    masked_pass = "••••••••" if (password and password != "NONE") else "NONE"
    pass_display = f"{masked_pass} ({password})" if (password and password != "NONE") else "NONE"

    table.add_row("Service / App Name", site_name if site_name else "NONE")
    table.add_row("Username / Email", username if username else "NONE")
    table.add_row("Password", pass_display)
    table.add_row("Category", category if category else "NONE")
    table.add_row("Notes", notes if notes else "NONE")

    panel = Panel(
        table,
        title="🔐 CREDENTIAL PREVIEW SUMMARY",
        border_style="cyan",
        padding=(1, 2),
    )
    console.print()
    console.print(panel)


def display_full_credential_details(item: Dict[str, Any], raw_pwd: str) -> None:
    """
    Display unmasked credential details in a formatted Rich Panel.

    Args:
        item (Dict[str, Any]): Credential dictionary.
        raw_pwd (str): Unmasked plaintext password.
    """
    table = Table(show_header=False, box=box.ROUNDED, border_style="cyan")
    table.add_column("Field", style="bold yellow", width=20)
    table.add_column("Value", style="bold white")

    table.add_row("Service / App Name", str(item.get("site_name", "NONE")))
    table.add_row("Username / Email", str(item.get("username", "NONE")))
    table.add_row("Password (Unmasked)", raw_pwd if raw_pwd else "NONE")
    table.add_row("Category", str(item.get("category", "NONE")))
    table.add_row("Notes / Remarks", str(item.get("notes", "NONE")))
    table.add_row("Date Created", str(item.get("date_created", "Unknown")))
    table.add_row("Last Updated", str(item.get("last_updated", "Unknown")))

    panel = Panel(
        table,
        title=f"🔓 CREDENTIAL DETAILS - {item.get('site_name')}",
        border_style="cyan",
        padding=(1, 2),
    )
    console.print()
    console.print(panel)


def render_credentials_table(creds: List[Dict[str, Any]]) -> None:
    """
    Render saved credentials list inside a Rich Table with masked passwords.

    Args:
        creds (List[Dict[str, Any]]): List of credential dictionaries.
    """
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
            str(item.get("site_name", "NONE")),
            str(item.get("username", "NONE")),
            str(item.get("password", "NONE")),
            str(item.get("category", "NONE")),
            str(item.get("notes", "NONE")),
        ]
        if "match_score" in item:
            row_data.append(f"{item['match_score']}%")
        row_data.append(str(item.get("last_updated", "")))
        table.add_row(*row_data)

    console.print(table)
    console.print()


def display_audit_report(audit_data: Dict[str, Any]) -> None:
    """
    Display formatted security audit summary and flagged issues table.

    Args:
        audit_data (Dict[str, Any]): Result dictionary from `audit_vault`.
    """
    score = audit_data.get("security_score", 0)
    grade = audit_data.get("grade", "F")

    if grade in ["A+", "A"]:
        grade_style = "bold bright_green"
    elif grade == "B":
        grade_style = "bold green"
    elif grade == "C":
        grade_style = "bold yellow"
    else:
        grade_style = "bold red"

    summary_text = (
        f"Security Health Score: [{grade_style}]{score}/100[/{grade_style}]  |  "
        f"Grade: [{grade_style}]{grade}[/{grade_style}]\n"
        f"Total Logins: [bold white]{audit_data.get('total_credentials', 0)}[/bold white]  |  "
        f"Reused Passwords: [bold red]{audit_data.get('reused_count', 0)}[/bold red]  |  "
        f"Weak Passwords: [bold yellow]{audit_data.get('weak_count', 0)}[/bold yellow]  |  "
        f"Missing Passwords: [bold magenta]{audit_data.get('missing_count', 0)}[/bold magenta]"
    )
    console.print(Panel(Align.center(summary_text), title="VAULT SECURITY AUDIT", border_style="cyan"))
    console.print()

    issues = audit_data.get("issues", [])
    if issues:
        table = Table(title="Flagged Security Risks", show_header=True, header_style="bold red")
        table.add_column("Service / App", style="bold cyan")
        table.add_column("Username / Email", style="yellow")
        table.add_column("Detected Issues & Recommendations", style="bold red")

        for item in issues:
            issue_str = " • " + "\n • ".join(item.get("issues", []))
            table.add_row(item.get("site_name", "NONE"), item.get("username", "NONE"), issue_str)

        console.print(table)
    else:
        console.print("[bold green]🎉 Excellent! No security risks or password reuse detected in your vault.[/bold green]\n")


def display_import_summary_card(
    file_name: str, total_records: int, new_count: int, dup_count: int, strategy: str
) -> None:
    """
    Display preview summary before executing a vault import.
    """
    table = Table(show_header=False, box=box.ROUNDED, border_style="cyan")
    table.add_column("Property", style="bold yellow", width=26)
    table.add_column("Details", style="bold white")

    table.add_row("Backup File", file_name)
    table.add_row("Total Records in File", str(total_records))
    table.add_row("New Credentials to Add", str(new_count))
    table.add_row("Conflicting / Duplicates Found", str(dup_count))
    table.add_row("Conflict Strategy Selected", strategy.capitalize())

    panel = Panel(table, title="📥 VAULT IMPORT PREVIEW SUMMARY", border_style="cyan", padding=(1, 2))
    console.print()
    console.print(panel)
    console.print()
