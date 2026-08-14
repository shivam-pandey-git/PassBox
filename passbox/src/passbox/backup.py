"""
PassBox Vault Backup and Export Module.

Handles exporting vault credentials to JSON or CSV formats with security warnings.
"""

import csv
import json
from datetime import datetime
from pathlib import Path
from typing import Optional, Tuple, List, Dict

from passbox import excel_storage
from passbox.config import get_data_dir, apply_file_permissions


def get_backup_dir() -> Path:
    """Get or create the default backup directory with restricted permissions."""
    backup_dir = get_data_dir() / "backups"
    backup_dir.mkdir(parents=True, exist_ok=True)
    apply_file_permissions(backup_dir)
    return backup_dir


def export_vault_json(
    output_path: Optional[Path] = None, file_path: Optional[Path] = None
) -> Tuple[bool, str, Path]:
    """
    Export all vault credentials to a JSON backup file.

    Args:
        output_path (Optional[Path]): Destination file path.
        file_path (Optional[Path]): Source Excel file path override.

    Returns:
        Tuple[bool, str, Path]: Success status, status message, and output file path.
    """
    try:
        creds = excel_storage.get_all_credentials(file_path=file_path, mask_passwords=False)

        if output_path is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = get_backup_dir() / f"passbox_backup_{timestamp}.json"

        data = {
            "exported_at": datetime.now().isoformat(),
            "app": "PassBox Vault",
            "total_records": len(creds),
            "credentials": creds,
        }

        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

        apply_file_permissions(output_path)
        return True, f"Successfully exported {len(creds)} record(s) to JSON backup.", output_path
    except Exception as e:
        return False, f"Export failed: {str(e)}", output_path or get_backup_dir()


def export_vault_csv(
    output_path: Optional[Path] = None, file_path: Optional[Path] = None
) -> Tuple[bool, str, Path]:
    """
    Export all vault credentials to a CSV file.

    Args:
        output_path (Optional[Path]): Destination CSV file path.
        file_path (Optional[Path]): Source Excel file path override.

    Returns:
        Tuple[bool, str, Path]: Success status, status message, and output file path.
    """
    try:
        creds = excel_storage.get_all_credentials(file_path=file_path, mask_passwords=False)

        if output_path is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = get_backup_dir() / f"passbox_backup_{timestamp}.csv"

        output_path.parent.mkdir(parents=True, exist_ok=True)
        headers = ["Site Name", "Username", "Password", "Category", "Notes", "Date Created", "Last Updated"]

        with open(output_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(headers)
            for c in creds:
                writer.writerow([
                    c.get("site_name", "NONE"),
                    c.get("username", "NONE"),
                    c.get("raw_password", "NONE"),
                    c.get("category", "NONE"),
                    c.get("notes", "NONE"),
                    c.get("date_created", ""),
                    c.get("last_updated", ""),
                ])

        apply_file_permissions(output_path)
        return True, f"Successfully exported {len(creds)} record(s) to CSV file.", output_path
    except Exception as e:
        return False, f"Export failed: {str(e)}", output_path or get_backup_dir()


def parse_backup_file(file_path: Path) -> Tuple[bool, str, List[Dict[str, str]]]:
    """
    Parse a JSON or CSV backup file into a standardized list of credential dicts.

    Args:
        file_path (Path): File path of backup file.

    Returns:
        Tuple[bool, str, List[Dict[str, str]]]: Success flag, error/status message, and records list.
    """
    if not file_path.exists() or not file_path.is_file():
        return False, f"File does not exist or is not a valid file: '{file_path}'", []

    ext = file_path.suffix.lower()
    records = []

    try:
        if ext == ".json":
            with open(file_path, "r", encoding="utf-8") as f:
                content = json.load(f)

            if isinstance(content, dict) and "credentials" in content:
                raw_list = content["credentials"]
            elif isinstance(content, list):
                raw_list = content
            else:
                return False, "JSON file format is invalid (expected list or object with 'credentials' array).", []

            for item in raw_list:
                if not isinstance(item, dict):
                    continue
                site_name = (
                    item.get("site_name")
                    or item.get("Site Name")
                    or item.get("service")
                    or item.get("app")
                    or item.get("name")
                    or item.get("title")
                    or "NONE"
                )
                username = (
                    item.get("username")
                    or item.get("Username")
                    or item.get("user")
                    or item.get("email")
                    or item.get("login")
                    or "NONE"
                )
                password = (
                    item.get("raw_password")
                    or item.get("password")
                    or item.get("Password")
                    or item.get("pass")
                    or "NONE"
                )
                category = item.get("category") or item.get("Category") or item.get("group") or item.get("folder") or "NONE"
                notes = item.get("notes") or item.get("Notes") or item.get("remark") or item.get("comment") or "NONE"

                records.append({
                    "site_name": str(site_name).strip() if str(site_name).strip() else "NONE",
                    "username": str(username).strip() if str(username).strip() else "NONE",
                    "password": str(password).strip() if str(password).strip() else "NONE",
                    "category": str(category).strip() if str(category).strip() else "NONE",
                    "notes": str(notes).strip() if str(notes).strip() else "NONE",
                })

        elif ext == ".csv":
            with open(file_path, "r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                if reader.fieldnames is None:
                    return False, "CSV file is empty or missing headers.", []

                field_map = {fn.strip().lower(): fn for fn in reader.fieldnames if fn}

                def get_val(row: dict, keys: list) -> str:
                    for k in keys:
                        if k in field_map and row.get(field_map[k]):
                            val = str(row[field_map[k]]).strip()
                            if val:
                                return val
                    return "NONE"

                for row in reader:
                    site_name = get_val(row, ["site name", "sitename", "service", "app", "name", "title"])
                    username = get_val(row, ["username", "user", "email", "login"])
                    password = get_val(row, ["password", "pass", "raw_password", "raw password"])
                    category = get_val(row, ["category", "cat", "group", "folder"])
                    notes = get_val(row, ["notes", "note", "remark", "comment"])

                    records.append({
                        "site_name": site_name,
                        "username": username,
                        "password": password,
                        "category": category,
                        "notes": notes,
                    })

        else:
            return False, f"Unsupported file format '{ext}'. Only .json and .csv files are supported.", []

        return True, f"Successfully parsed {len(records)} credential(s).", records

    except Exception as e:
        return False, f"Failed to parse backup file: {str(e)}", []


def import_vault_records(
    records: List[Dict[str, str]],
    duplicate_strategy: str = "skip",
    file_path: Optional[Path] = None,
    individual_choices: Optional[Dict[Tuple[str, str], str]] = None,
) -> Tuple[int, int, int]:
    """
    Import parsed credential records into the storage vault.

    Args:
        records (List[Dict[str, str]]): Standardized list of credential records.
        duplicate_strategy (str): Strategy for duplicates ('skip', 'overwrite', or 'individual').
        file_path (Optional[Path]): Vault storage file path override.
        individual_choices (Optional[Dict[Tuple[str, str], str]]): Choices dict for individual strategy.

    Returns:
        Tuple[int, int, int]: Count of (added, updated, skipped) records.
    """
    added_count = 0
    updated_count = 0
    skipped_count = 0

    if individual_choices is None:
        individual_choices = {}

    for rec in records:
        site_name = rec.get("site_name", "NONE")
        username = rec.get("username", "NONE")
        password = rec.get("password", "NONE")
        category = rec.get("category", "NONE")
        notes = rec.get("notes", "NONE")

        is_dup = excel_storage.check_duplicate(site_name, username, file_path=file_path)

        if not is_dup:
            excel_storage.save_credential(
                site_name=site_name,
                username=username,
                password=password,
                category=category,
                notes=notes,
                mode="new",
                file_path=file_path,
            )
            added_count += 1
        else:
            # Handle duplicate strategy
            strategy = duplicate_strategy
            if strategy == "individual":
                key = (site_name.strip().lower(), username.strip().lower())
                strategy = individual_choices.get(key, "skip")

            if strategy == "overwrite":
                excel_storage.save_credential(
                    site_name=site_name,
                    username=username,
                    password=password,
                    category=category,
                    notes=notes,
                    mode="update",
                    file_path=file_path,
                )
                updated_count += 1
            else:  # 'skip'
                skipped_count += 1

    return added_count, updated_count, skipped_count
