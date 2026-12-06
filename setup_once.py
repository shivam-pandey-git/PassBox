"""
One-time setup script for PassBox (`pbx`).

Run this file once from the repository root to:
  1. Create a `.venv` virtual environment.
  2. Install all runtime and development dependencies.
  3. Install PassBox in editable mode (registering the `pbx` command).
"""

import os
import subprocess
import sys
from pathlib import Path

MIN_PYTHON = (3, 11)
ROOT_DIR = Path(__file__).resolve().parent
PASSBOX_DIR = ROOT_DIR / "passbox"
VENV_DIR = ROOT_DIR / ".venv"


def get_venv_python(venv_dir: Path) -> Path:
    """Return the Python executable path inside `venv_dir` for the current OS."""
    if os.name == "nt":
        return venv_dir / "Scripts" / "python.exe"
    return venv_dir / "bin" / "python"


def run_step(command: list[str], label: str) -> None:
    """Run a setup command and exit with a clear message if it fails."""
    print(f"\n--> {label}...")
    try:
        subprocess.run(command, check=True)
    except subprocess.CalledProcessError as exc:
        print(f"\nSetup failed during: {label} (exit code {exc.returncode}).")
        print("Check your internet connection and Python installation, then try again.")
        sys.exit(exc.returncode)


def print_completion_message() -> None:
    """Print simple next-step instructions after setup completes."""
    print("\n" + "=" * 60)
    print("Setup complete!")
    print("You don't need to do this again.")
    print("Your virtual environment, dependencies, and PassBox (`pbx`) are ready.")
    print("\nFrom now on, just activate the virtual environment and run `pbx`:")
    if os.name == "nt":
        print("  PowerShell : .\\.venv\\Scripts\\Activate.ps1")
        print("  CMD        : .\\.venv\\Scripts\\activate.bat")
    else:
        print("  macOS/Linux: source .venv/bin/activate")
    print("  Start app  : pbx")
    print("  Run tests  : pytest")
    print("=" * 60 + "\n")


def main() -> None:
    """Create `.venv`, install dependencies, and install PassBox."""
    if sys.version_info < MIN_PYTHON:
        req = f"{MIN_PYTHON[0]}.{MIN_PYTHON[1]}"
        cur = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
        print(f"Python {req}+ is required, but you are running Python {cur}.")
        sys.exit(1)

    if not (PASSBOX_DIR / "pyproject.toml").exists():
        print(f"Could not find PassBox package inside: {PASSBOX_DIR}")
        sys.exit(1)

    venv_python = get_venv_python(VENV_DIR)
    if not venv_python.exists():
        run_step([sys.executable, "-m", "venv", str(VENV_DIR)], "Creating virtual environment (.venv)")
    else:
        print(f"\n--> Using existing virtual environment: {VENV_DIR}")

    req_dev = PASSBOX_DIR / "requirements-dev.txt"
    if req_dev.exists():
        run_step(
            [str(venv_python), "-m", "pip", "install", "-r", str(req_dev)],
            "Installing dependencies and dev tools",
        )

    run_step(
        [str(venv_python), "-m", "pip", "install", "-e", f"{PASSBOX_DIR}[dev]"],
        "Installing PassBox (`pbx`)",
    )

    print_completion_message()


if __name__ == "__main__":
    main()
