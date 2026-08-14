"""
Configuration module for PassBox.

This module handles application settings, file storage locations using `platformdirs`,
and secure permission hardening for data storage directories.
"""

import os
from pathlib import Path
import platformdirs

# Application Constants
APP_NAME = "passbox"
APP_DISPLAY_NAME = "PassBox"
EXCEL_FILENAME = "passwords.xlsx"
AUTH_FILENAME = "master_auth.json"

# Default Password Generator Settings
DEFAULT_PASSWORD_LENGTH = 16
MIN_PASSWORD_LENGTH = 4
MAX_PASSWORD_LENGTH = 128


def get_data_dir() -> Path:
    """
    Get the OS-appropriate application data directory path.
    Uses platformdirs to adhere to standard OS data directories:
      - Linux: ~/.local/share/passbox
      - macOS: ~/Library/Application Support/passbox
      - Windows: C:\\Users\\<user>\\AppData\\Local\\passbox

    Returns:
        Path: Path object pointing to the passbox data directory.
    """
    # Obtain user data directory path for PassBox
    data_dir_str = platformdirs.user_data_dir(appname=APP_NAME, appauthor=False)
    data_dir = Path(data_dir_str)

    # Ensure the directory exists
    data_dir.mkdir(parents=True, exist_ok=True)

    # Security Hardening: Set directory permissions to 0700 (Owner Read/Write/Execute only)
    # Note: On Windows, os.chmod has limited effect, but we execute it safely.
    try:
        os.chmod(data_dir, 0o700)
    except Exception:
        # Ignore permission setting errors on platforms that do not support POSIX modes
        pass

    return data_dir


def get_excel_file_path() -> Path:
    """
    Get the full file path for the Excel passwords storage file.

    Returns:
        Path: Path object for passwords.xlsx inside the user data directory.
    """
    return get_data_dir() / EXCEL_FILENAME


def get_auth_file_path() -> Path:
    """
    Get the full file path for the Master Password authentication metadata file.

    Returns:
        Path: Path object for master_auth.json inside the user data directory.
    """
    return get_data_dir() / AUTH_FILENAME


def apply_file_permissions(file_path: Path) -> None:
    """
    Apply restricted security permissions (0600 - Owner Read/Write only) to a file.

    Args:
        file_path (Path): Path to the target file.
    """
    if file_path.exists():
        try:
            # 0600: read/write by owner only
            os.chmod(file_path, 0o600)
        except Exception:
            # Ignore permission setting errors on platforms without POSIX permission support
            pass
