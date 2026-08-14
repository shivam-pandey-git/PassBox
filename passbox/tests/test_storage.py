"""
Unit tests for Excel storage module (`src/passbox/excel_storage.py`).
"""

import os
from pathlib import Path
import pytest
import openpyxl

from passbox import excel_storage
from passbox.excel_storage import HEADERS


@pytest.fixture
def temp_excel_file(tmp_path: Path) -> Path:
    """Fixture providing a path to a temporary Excel file inside a isolated temp directory."""
    return tmp_path / "test_passwords.xlsx"


def test_ensure_excel_file_creates_file_with_headers(temp_excel_file: Path):
    """Test creating Excel workbook with headers and proper column structure."""
    target = excel_storage.ensure_excel_file_exists(temp_excel_file)
    assert target.exists()

    wb = openpyxl.load_workbook(target)
    ws = wb.active
    header_row = [cell.value for cell in ws[1]]
    assert header_row == HEADERS
    wb.close()


def test_save_and_retrieve_credentials(temp_excel_file: Path):
    """Test saving a new credential and retrieving it."""
    excel_storage.save_credential("GitHub", "octocat", "Secret123!", file_path=temp_excel_file)

    # Retrieve masked credentials
    masked = excel_storage.get_all_credentials(file_path=temp_excel_file, mask_passwords=True)
    assert len(masked) == 1
    assert masked[0]["site_name"] == "GitHub"
    assert masked[0]["username"] == "octocat"
    assert masked[0]["password"] == "••••••••"

    # Retrieve unmasked password
    unmasked_pass = excel_storage.get_unmasked_password("GitHub", "octocat", file_path=temp_excel_file)
    assert unmasked_pass == "Secret123!"


def test_duplicate_check_and_update(temp_excel_file: Path):
    """Test duplicate detection and updating existing credential."""
    excel_storage.save_credential("Google", "user@gmail.com", "Pass1", file_path=temp_excel_file)

    # Case-insensitive duplicate check
    assert excel_storage.check_duplicate("google", "USER@GMAIL.COM", file_path=temp_excel_file) is True
    assert excel_storage.check_duplicate("Yahoo", "user@gmail.com", file_path=temp_excel_file) is False

    # Update existing credential password
    excel_storage.save_credential("Google", "user@gmail.com", "NewPass99!", mode="update", file_path=temp_excel_file)

    updated_pass = excel_storage.get_unmasked_password("Google", "user@gmail.com", file_path=temp_excel_file)
    assert updated_pass == "NewPass99!"

    all_creds = excel_storage.get_all_credentials(file_path=temp_excel_file)
    assert len(all_creds) == 1  # Should update in place, not duplicate


def test_search_credentials(temp_excel_file: Path):
    """Test searching credentials by query term."""
    excel_storage.save_credential("Twitter", "alice", "pass1", file_path=temp_excel_file)
    excel_storage.save_credential("Twitch", "bob", "pass2", file_path=temp_excel_file)
    excel_storage.save_credential("Amazon", "alice_shopper", "pass3", file_path=temp_excel_file)

    # Search for 'twi' (matches Twitter and Twitch)
    twi_results = excel_storage.search_credentials("twi", file_path=temp_excel_file)
    assert len(twi_results) == 2

    # Search for 'alice' (matches Twitter username and Amazon username)
    alice_results = excel_storage.search_credentials("alice", file_path=temp_excel_file)
    assert len(alice_results) == 2


def test_delete_credential(temp_excel_file: Path):
    """Test deleting an existing credential."""
    excel_storage.save_credential("Facebook", "mark", "fb_pass", file_path=temp_excel_file)
    excel_storage.save_credential("LinkedIn", "mark", "li_pass", file_path=temp_excel_file)

    assert len(excel_storage.get_all_credentials(file_path=temp_excel_file)) == 2

    # Delete Facebook
    deleted = excel_storage.delete_credential("Facebook", "mark", file_path=temp_excel_file)
    assert deleted is True

    creds_remaining = excel_storage.get_all_credentials(file_path=temp_excel_file)
    assert len(creds_remaining) == 1
    assert creds_remaining[0]["site_name"] == "LinkedIn"


def test_file_permissions(temp_excel_file: Path):
    """Test that file permission function executes without errors."""
    excel_storage.ensure_excel_file_exists(temp_excel_file)
    assert temp_excel_file.exists()


def test_optional_fields_and_none_defaults(temp_excel_file: Path):
    """Test saving credentials with empty/missing optional fields defaults to 'NONE'."""
    excel_storage.save_credential(
        site_name="",
        username="",
        password="",
        category="",
        notes="",
        file_path=temp_excel_file,
    )

    creds = excel_storage.get_all_credentials(file_path=temp_excel_file, mask_passwords=False)
    assert len(creds) == 1
    assert creds[0]["site_name"] == "NONE"
    assert creds[0]["username"] == "NONE"
    assert creds[0]["password"] == "NONE"
    assert creds[0]["category"] == "NONE"
    assert creds[0]["notes"] == "NONE"


def test_category_and_notes_storage(temp_excel_file: Path):
    """Test saving credential with explicit Category and Notes."""
    excel_storage.save_credential(
        site_name="HDFC Bank",
        username="user123",
        password="BankPass99*",
        category="Banking & Financial",
        notes="Primary savings account",
        file_path=temp_excel_file,
    )

    creds = excel_storage.get_all_credentials(file_path=temp_excel_file, mask_passwords=False)
    assert len(creds) == 1
    assert creds[0]["site_name"] == "HDFC Bank"
    assert creds[0]["category"] == "Banking & Financial"
    assert creds[0]["notes"] == "Primary savings account"


def test_fuzzy_search_tiered_and_typo_tolerant(temp_excel_file: Path):
    """Test tiered fuzzy search including exact, prefix, substring across fields, and typo tolerance."""
    excel_storage.save_credential("GitHub", "octocat", "pass1", category="Dev Work", notes="Personal repo", file_path=temp_excel_file)
    excel_storage.save_credential("Netflix", "movie_lover", "pass2", category="Entertainment", notes="Family plan", file_path=temp_excel_file)
    excel_storage.save_credential("HDFC Bank", "user1", "pass3", category="Banking", notes="Salary account", file_path=temp_excel_file)

    # 1. Exact match (Score 100)
    res_exact = excel_storage.search_credentials("GitHub", file_path=temp_excel_file)
    assert len(res_exact) >= 1
    assert res_exact[0]["site_name"] == "GitHub"
    assert res_exact[0]["match_score"] == 100

    # 2. Substring match across Category/Notes (Score 55 - 75)
    res_notes = excel_storage.search_credentials("repo", file_path=temp_excel_file)
    assert len(res_notes) == 1
    assert res_notes[0]["site_name"] == "GitHub"

    # 3. Typo-tolerant fuzzy match ("netflx" -> Netflix)
    res_typo = excel_storage.search_credentials("netflx", file_path=temp_excel_file)
    assert len(res_typo) >= 1
    assert res_typo[0]["site_name"] == "Netflix"


def test_update_credential(temp_excel_file: Path):
    """Test updating existing credential entry with update_credential."""
    excel_storage.save_credential("OldService", "old_user", "OldPass", category="OldCat", notes="OldNotes", file_path=temp_excel_file)

    updated = excel_storage.update_credential(
        old_site="OldService",
        old_user="old_user",
        new_site="NewService",
        new_user="new_user",
        new_pass="NewPass123!",
        new_cat="NewCat",
        new_notes="NewNotes",
        file_path=temp_excel_file,
    )
    assert updated is True

    all_c = excel_storage.get_all_credentials(file_path=temp_excel_file, mask_passwords=False)
    assert len(all_c) == 1
    assert all_c[0]["site_name"] == "NewService"
    assert all_c[0]["username"] == "new_user"
    assert all_c[0]["raw_password"] == "NewPass123!"
    assert all_c[0]["category"] == "NewCat"
    assert all_c[0]["notes"] == "NewNotes"


