"""
Unit tests for master password authentication module (`src/passbox/auth.py`).
"""

import json
from pathlib import Path
import pytest

from passbox import auth


@pytest.fixture
def temp_auth_file(tmp_path: Path) -> Path:
    """Fixture providing a path to a temporary auth file."""
    return tmp_path / "master_auth.json"


def test_is_master_password_set_initially_false(temp_auth_file: Path):
    """Test that master password set status is False before setup."""
    assert auth.is_master_password_set(temp_auth_file) is False


def test_set_and_verify_master_password(temp_auth_file: Path):
    """Test creating a master password and verifying valid and invalid credentials."""
    auth.set_master_password("MySuperSecret123!", temp_auth_file)
    assert auth.is_master_password_set(temp_auth_file) is True

    # Check valid password
    assert auth.verify_master_password("MySuperSecret123!", temp_auth_file) is True

    # Check invalid password
    assert auth.verify_master_password("WrongPassword", temp_auth_file) is False
    assert auth.verify_master_password("", temp_auth_file) is False


def test_empty_master_password_raises_error(temp_auth_file: Path):
    """Test that setting an empty master password raises ValueError."""
    with pytest.raises(ValueError, match="Master password cannot be empty"):
        auth.set_master_password("", temp_auth_file)


def test_unique_salt_per_password(tmp_path: Path):
    """Test that unique salt is generated each time a password is set."""
    file1 = tmp_path / "auth1.json"
    file2 = tmp_path / "auth2.json"

    auth.set_master_password("SamePassword123", file1)
    auth.set_master_password("SamePassword123", file2)

    with open(file1, "r") as f1, open(file2, "r") as f2:
        data1 = json.load(f1)
        data2 = json.load(f2)

    assert data1["salt"] != data2["salt"]
    assert data1["hash"] != data2["hash"]


def test_change_master_password(temp_auth_file: Path):
    """Test changing master password workflow."""
    auth.set_master_password("OldPassword123!", temp_auth_file)

    # Attempt change with wrong current password
    success, msg = auth.change_master_password("WrongCurrent", "NewPassword123!", temp_auth_file)
    assert success is False
    assert "incorrect" in msg.lower()
    assert auth.verify_master_password("OldPassword123!", temp_auth_file) is True

    # Successful change
    success, msg = auth.change_master_password("OldPassword123!", "NewPassword123!", temp_auth_file)
    assert success is True
    assert auth.verify_master_password("OldPassword123!", temp_auth_file) is False
    assert auth.verify_master_password("NewPassword123!", temp_auth_file) is True
