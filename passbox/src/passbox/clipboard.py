"""
Clipboard manager module for PassBox.

Provides safe interaction with the system clipboard using `pyperclip`,
handling missing clipboard drivers or system errors gracefully without crashing.
"""

from typing import Tuple
import pyperclip


def copy_to_clipboard(text: str) -> Tuple[bool, str]:
    """
    Copy a given text string to the system clipboard.

    Args:
        text (str): Text string to copy.

    Returns:
        Tuple[bool, str]:
            - bool: True if successfully copied, False otherwise.
            - str: User-facing result message.
    """
    try:
        # Attempt to copy text to system clipboard using pyperclip
        pyperclip.copy(text)
        return True, "✓ Password copied to clipboard!"
    except Exception:
        # Catch clipboard exceptions (e.g. xclip missing on Linux or permission issues)
        return False, "⚠ Unable to copy password to clipboard."
