"""
UI Formatting & Presentation Module for PassBox (`passbox.ui.formatters`).

Contains visual formatting components, Rich tables, preview cards, headers,
and strength badge displays. All formatting uses tokens defined in `passbox.ui.theme`.

Connections:
  - Consumes theme tokens from `passbox.ui.theme`.
  - Imported by `passbox.terminal` to render screens and summaries.
"""

from typing import List, Dict, Any
from rich import box
from rich.align import Align
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from passbox.ui.theme import (
    console,
    COLOR_PRIMARY,
    COLOR_SUCCESS,
    COLOR_WARNING,
    COLOR_ERROR,
    COLOR_SECONDARY,
    STYLE_RATING_WEAK,
    STYLE_RATING_MEDIUM,
    STYLE_RATING_STRONG,
    STYLE_RATING_VERY_STRONG,
)


def display_header() -> None:
    """Display the main application header banner."""
    header_text = Text()
    header_text.append("📦 PASSBOX", style="bold cyan")
    header_text.append(" — Secure CLI Password Vault", style="dim white")

    panel = Panel(
        Align.center(header_text),
        border_style="cyan",
        padding=(0, 2),
    )
    console.print(panel)
    console.print()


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

    # Select badge style based on rating
    if rating == "WEAK":
        style = STYLE_RATING_WEAK
    elif rating == "MEDIUM":
        style = STYLE_RATING_MEDIUM
    elif rating == "STRONG":
        style = STYLE_RATING_STRONG
    else:  # VERY STRONG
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


def display_full_credential_details(item: Dict[str, str], raw_pwd: str) -> None:
    """
    Display unmasked credential details in a formatted Rich Panel.

    Args:
        item (Dict[str, str]): Credential dictionary.
        raw_pwd (str): Unmasked plaintext password.
    """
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
            item.get("site_name", "NONE"),
            item.get("username", "NONE"),
            item.get("password", "NONE"),
            item.get("category", "NONE"),
            item.get("notes", "NONE"),
        ]
        if "match_score" in item:
            row_data.append(f"{item['match_score']}%")
        row_data.append(item.get("last_updated", ""))
        table.add_row(*row_data)

    console.print(table)
    console.print()
