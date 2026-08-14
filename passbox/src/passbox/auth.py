"""
Master Password Authentication module for PassBox (`auth.py`).

Provides cryptographically secure master password creation, hashing using PBKDF2-HMAC-SHA256
with random salt, authentication verification, and master password change workflows.
"""

import hashlib
import hmac
import json
import secrets
from pathlib import Path
from typing import Optional, Tuple

from passbox.config import get_auth_file_path, apply_file_permissions

# Security parameters for PBKDF2 HMAC SHA256
SALT_BYTE_SIZE = 16
HASH_ITERATIONS = 100_000
HASH_ALGORITHM = "sha256"


def _get_target_auth_path(custom_path: Optional[Path] = None) -> Path:
    """Resolve master authentication metadata file path."""
    if custom_path is not None:
        custom_path.parent.mkdir(parents=True, exist_ok=True)
        return custom_path
    return get_auth_file_path()


def is_master_password_set(file_path: Optional[Path] = None) -> bool:
    """
    Check if a master password hash file already exists in the configuration directory.

    Args:
        file_path (Optional[Path]): Override auth file path (useful for testing).

    Returns:
        bool: True if master password hash exists, False otherwise.
    """
    target_path = _get_target_auth_path(file_path)
    return target_path.exists() and target_path.stat().st_size > 0


def set_master_password(password: str, file_path: Optional[Path] = None) -> None:
    """
    Create or overwrite the Master Password hash metadata file using PBKDF2 HMAC SHA256.

    Args:
        password (str): Plaintext master password to hash and store securely.
        file_path (Optional[Path]): Override auth file path (useful for testing).

    Raises:
        ValueError: If password is empty.
    """
    if not password:
        raise ValueError("Master password cannot be empty.")

    target_path = _get_target_auth_path(file_path)

    # Generate a cryptographically secure random 16-byte salt
    salt = secrets.token_bytes(SALT_BYTE_SIZE)

    # Compute key derivation hash using PBKDF2 HMAC SHA256
    derived_hash = hashlib.pbkdf2_hmac(
        HASH_ALGORITHM,
        password.encode("utf-8"),
        salt,
        HASH_ITERATIONS,
    )

    auth_data = {
        "salt": salt.hex(),
        "hash": derived_hash.hex(),
        "iterations": HASH_ITERATIONS,
        "algorithm": HASH_ALGORITHM,
    }

    # Write auth metadata to JSON file
    with open(target_path, "w", encoding="utf-8") as f:
        json.dump(auth_data, f, indent=2)

    # Apply restricted security permissions (0600)
    apply_file_permissions(target_path)


def verify_master_password(password: str, file_path: Optional[Path] = None) -> bool:
    """
    Verify an entered password against the stored Master Password hash.

    Args:
        password (str): Candidate plaintext password to verify.
        file_path (Optional[Path]): Override auth file path.

    Returns:
        bool: True if password matches the stored hash, False otherwise.
    """
    target_path = _get_target_auth_path(file_path)
    if not target_path.exists():
        return False

    try:
        with open(target_path, "r", encoding="utf-8") as f:
            auth_data = json.load(f)

        salt = bytes.fromhex(auth_data["salt"])
        stored_hash = bytes.fromhex(auth_data["hash"])
        iterations = auth_data.get("iterations", HASH_ITERATIONS)
        algorithm = auth_data.get("algorithm", HASH_ALGORITHM)

        # Compute candidate hash
        candidate_hash = hashlib.pbkdf2_hmac(
            algorithm,
            password.encode("utf-8"),
            salt,
            iterations,
        )

        # Use constant-time comparison to prevent timing side-channel attacks
        return hmac.compare_digest(candidate_hash, stored_hash)

    except (json.JSONDecodeError, KeyError, ValueError):
        return False


def change_master_password(
    current_password: str, new_password: str, file_path: Optional[Path] = None
) -> Tuple[bool, str]:
    """
    Change the Master Password after validating current password.

    Args:
        current_password (str): Existing master password.
        new_password (str): New master password to set.
        file_path (Optional[Path]): Override auth file path.

    Returns:
        Tuple[bool, str]: (Success boolean, result message).
    """
    if not verify_master_password(current_password, file_path=file_path):
        return False, "Current master password is incorrect."

    if not new_password:
        return False, "New master password cannot be empty."

    set_master_password(new_password, file_path=file_path)
    return True, "✓ Master password changed successfully."
