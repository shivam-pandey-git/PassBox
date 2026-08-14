"""
Unit tests for PassBox Backup and Export module (`src/passbox/backup.py`).
"""

import json
import csv
from pathlib import Path
import pytest

from passbox import excel_storage
from passbox import backup


@pytest.fixture
def temp_excel_file(tmp_path: Path) -> Path:
    """Fixture for temporary Excel storage."""
    file_p = tmp_path / "vault.xlsx"
    excel_storage.save_credential("Google", "user@gmail.com", "Pass1!", category="Social Media", notes="Main", file_path=file_p)
    return file_p


def test_export_vault_json(temp_excel_file: Path, tmp_path: Path):
    """Test exporting vault to JSON file."""
    json_path = tmp_path / "backup.json"
    ok, msg, out_p = backup.export_vault_json(output_path=json_path, file_path=temp_excel_file)
    assert ok is True
    assert out_p.exists()

    with open(out_p, "r", encoding="utf-8") as f:
        data = json.load(f)

    assert data["total_records"] == 1
    assert data["credentials"][0]["site_name"] == "Google"
    assert data["credentials"][0]["raw_password"] == "Pass1!"


def test_export_vault_csv(temp_excel_file: Path, tmp_path: Path):
    """Test exporting vault to CSV file."""
    csv_path = tmp_path / "backup.csv"
    ok, msg, out_p = backup.export_vault_csv(output_path=csv_path, file_path=temp_excel_file)
    assert ok is True
    assert out_p.exists()

    with open(out_p, "r", encoding="utf-8") as f:
        reader = list(csv.reader(f))

    assert len(reader) == 2  # Header + 1 data row
    assert reader[1][0] == "Google"
    assert reader[1][2] == "Pass1!"


def test_parse_backup_file_json(tmp_path: Path):
    """Test parsing valid JSON backup files."""
    json_path = tmp_path / "import.json"
    data = {
        "credentials": [
            {"site_name": "GitHub", "username": "octocat", "raw_password": "SecretPass123!", "category": "Work", "notes": "Dev"},
            {"site_name": "Netflix", "username": "movie_fan", "raw_password": "StreamPass99#"},
        ]
    }
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(data, f)

    ok, msg, records = backup.parse_backup_file(json_path)
    assert ok is True
    assert len(records) == 2
    assert records[0]["site_name"] == "GitHub"
    assert records[0]["category"] == "Work"
    assert records[1]["category"] == "NONE"  # Missing field defaults to NONE


def test_parse_backup_file_csv(tmp_path: Path):
    """Test parsing valid CSV backup files with standard headers."""
    csv_path = tmp_path / "import.csv"
    headers = ["Service", "Email", "Password", "Folder", "Comment"]
    rows = [
        ["Amazon", "shopper@gmail.com", "BuyPass!1", "Shopping", "Prime account"],
    ]
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)

    ok, msg, records = backup.parse_backup_file(csv_path)
    assert ok is True
    assert len(records) == 1
    assert records[0]["site_name"] == "Amazon"
    assert records[0]["username"] == "shopper@gmail.com"
    assert records[0]["password"] == "BuyPass!1"
    assert records[0]["category"] == "Shopping"
    assert records[0]["notes"] == "Prime account"


def test_parse_backup_file_invalid_and_missing(tmp_path: Path):
    """Test error handling for non-existent or malformed backup files."""
    # Missing file
    missing_path = tmp_path / "does_not_exist.json"
    ok, msg, records = backup.parse_backup_file(missing_path)
    assert ok is False
    assert "does not exist" in msg

    # Invalid corrupted JSON
    bad_json = tmp_path / "corrupted.json"
    with open(bad_json, "w", encoding="utf-8") as f:
        f.write("{ invalid json structure")

    ok, msg, records = backup.parse_backup_file(bad_json)
    assert ok is False
    assert "Failed to parse" in msg

    # Unsupported format (.txt)
    txt_path = tmp_path / "backup.txt"
    txt_path.write_text("random text")
    ok, msg, records = backup.parse_backup_file(txt_path)
    assert ok is False
    assert "Unsupported file format" in msg


def test_import_vault_records_strategies(temp_excel_file: Path):
    """Test importing records with 'skip', 'overwrite', and 'individual' conflict strategies."""
    # Existing record in temp_excel_file: Google / user@gmail.com -> Pass1!

    records_to_import = [
        {"site_name": "Google", "username": "user@gmail.com", "password": "NewOverwrittenPass!", "category": "Tech", "notes": "Updated"},
        {"site_name": "Spotify", "username": "music_user", "password": "MusicPass99*", "category": "Entertainment", "notes": "Premium"},
    ]

    # Strategy 1: Skip duplicates
    added, updated, skipped = backup.import_vault_records(records_to_import, duplicate_strategy="skip", file_path=temp_excel_file)
    assert added == 1  # Spotify added
    assert updated == 0
    assert skipped == 1  # Google skipped

    # Verify Google password was NOT overwritten
    pass_google = excel_storage.get_unmasked_password("Google", "user@gmail.com", file_path=temp_excel_file)
    assert pass_google == "Pass1!"

    # Strategy 2: Overwrite duplicates
    added, updated, skipped = backup.import_vault_records(records_to_import, duplicate_strategy="overwrite", file_path=temp_excel_file)
    assert added == 0  # Spotify already exists now
    assert updated == 2  # Both Google and Spotify updated
    assert skipped == 0

    # Verify Google password WAS overwritten
    pass_google_new = excel_storage.get_unmasked_password("Google", "user@gmail.com", file_path=temp_excel_file)
    assert pass_google_new == "NewOverwrittenPass!"

