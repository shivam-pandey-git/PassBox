"""
Command Line Interface (CLI) module for PassBox (`pbx`).

Built using Typer to provide subcommand support and default interactive mode launch.
"""

import sys
from typing import Optional
import typer
from rich.console import Console

from passbox import __version__
from passbox.generator import generate_password
from passbox.strength import evaluate_password_strength
from passbox.clipboard import copy_to_clipboard
from passbox import terminal
from passbox import config

# Ensure UTF-8 output encoding for terminal on Windows platforms
if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

# Create Typer app instance
app = typer.Typer(
    name="pbx",
    help="PassBox - Secure Password Generator & Manager",
    add_completion=False,
)

console = Console()


def version_callback(value: bool) -> None:
    """Callback for --version flag."""
    if value:
        console.print(f"[bold cyan]PassBox (`pbx`)[/bold cyan] version: [green]{__version__}[/green]")
        raise typer.Exit()


@app.callback(invoke_without_command=True)
def main(
    ctx: typer.Context,
    version: Optional[bool] = typer.Option(
        None,
        "--version",
        "-v",
        help="Show PassBox application version and exit.",
        callback=version_callback,
        is_eager=True,
    ),
) -> None:
    """
    PassBox (`pbx`) - Secure Password Generator & Manager.

    Running `pbx` without any subcommands will launch the interactive terminal UI.
    """
    # If no subcommand was supplied on CLI, default to interactive UI
    if ctx.invoked_subcommand is None:
        terminal.start_interactive_ui()


@app.command()
def generate(
    length: int = typer.Option(
        config.DEFAULT_PASSWORD_LENGTH,
        "--length",
        "-l",
        help=f"Length of password (between {config.MIN_PASSWORD_LENGTH} and {config.MAX_PASSWORD_LENGTH}).",
    ),
    no_symbols: bool = typer.Option(
        False,
        "--no-symbols",
        help="Exclude special punctuation symbols from generated password.",
    ),
    no_numbers: bool = typer.Option(
        False,
        "--no-numbers",
        help="Exclude numbers from generated password.",
    ),
    copy: bool = typer.Option(
        False,
        "--copy",
        "-c",
        help="Automatically copy generated password to clipboard.",
    ),
) -> None:
    """
    Generate a cryptographically secure random password.

    Example:
        pbx generate
        pbx generate --length 20
    """
    try:
        # Generate password
        password = generate_password(
            length=length,
            include_symbols=not no_symbols,
            include_numbers=not no_numbers,
        )
        strength_info = evaluate_password_strength(password)

        # Render output
        terminal.display_header()
        terminal.display_password_box(password)
        terminal.display_strength_info(strength_info)

        if copy:
            _, msg = copy_to_clipboard(password)
            console.print(f"[bold green]{msg}[/bold green]\n")

    except ValueError as err:
        console.print(f"[bold red]Error:[/bold red] {err}")
        raise typer.Exit(code=1)
    except KeyboardInterrupt:
        console.print("\n[yellow]Operation cancelled.[/yellow]")
        raise typer.Exit(code=0)


if __name__ == "__main__":
    app()
