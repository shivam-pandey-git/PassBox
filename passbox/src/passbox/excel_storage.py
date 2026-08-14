"""
Excel storage module for PassBox using openpyxl.

Handles secure loading, saving, updating, searching, and deleting of credentials
stored in `passwords.xlsx` with automatic file permission hardening.
"""

from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional, Tuple, Any

import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

from passbox.config import get_excel_file_path, get_data_dir, apply_file_permissions

HEADERS = ["Site Name", "Username", "Password", "Category", "Notes", "Date Created", "Last Updated"]


def _get_target_path(custom_path: Optional[Path] = None) -> Path:
    """Helper to resolve storage file path (custom for testing or default app path)."""
    if custom_path is not None:
        # Ensure directory exists for custom path
        custom_path.parent.mkdir(parents=True, exist_ok=True)
        return custom_path
    return get_excel_file_path()


def ensure_excel_file_exists(file_path: Optional[Path] = None) -> Path:
    """
    Ensure the Excel storage file exists with proper headers and formatting.
    Sets directory (0700) and file (0600) permissions.

    Args:
        file_path (Optional[Path]): Custom file path for testing, or None for default.

    Returns:
        Path: Path object pointing to the initialized Excel file.
    """
    target_path = _get_target_path(file_path)

    # If default data directory, ensure directory permission security
    if file_path is None:
        get_data_dir()

    # Create new workbook if file does not exist
    if not target_path.exists():
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Credentials"

        # Append headers
        ws.append(HEADERS)

        # Style header row
        header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
        header_fill = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
        header_alignment = Alignment(horizontal="center", vertical="center")

        for col_num in range(1, len(HEADERS) + 1):
            cell = ws.cell(row=1, column=col_num)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment

        # Set default column widths
        column_widths = [25, 25, 30, 20, 30, 20, 20]
        for idx, width in enumerate(column_widths, start=1):
            col_letter = get_column_letter(idx)
            ws.column_dimensions[col_letter].width = width

        wb.save(target_path)

    # Ensure restricted permissions are applied
    apply_file_permissions(target_path)
    return target_path


def check_duplicate(site_name: str, username: str, file_path: Optional[Path] = None) -> bool:
    """
    Check if a credential entry with the given Site Name and Username already exists.

    Args:
        site_name (str): Site or service name.
        username (str): Username or email address.
        file_path (Optional[Path]): Storage file path override.

    Returns:
        bool: True if duplicate exists (case-insensitive), False otherwise.
    """
    target_path = ensure_excel_file_exists(file_path)
    wb = openpyxl.load_workbook(target_path)
    ws = wb.active

    clean_site = (site_name or "NONE").strip().lower()
    clean_user = (username or "NONE").strip().lower()

    for row in ws.iter_rows(min_row=2, values_only=True):
        if not row or row[0] is None:
            continue
        row_site = str(row[0]).strip().lower()
        row_user = str(row[1]).strip().lower() if len(row) > 1 and row[1] is not None else ""

        if row_site == clean_site and row_user == clean_user:
            wb.close()
            return True

    wb.close()
    return False


def save_credential(
    site_name: str = "NONE",
    username: str = "NONE",
    password: str = "NONE",
    category: str = "NONE",
    notes: str = "NONE",
    mode: str = "new",
    file_path: Optional[Path] = None,
) -> bool:
    """
    Save or update a credential entry in the Excel file.

    Args:
        site_name (str): Site or service name (defaults to "NONE" if empty).
        username (str): Username or email address (defaults to "NONE" if empty).
        password (str): Plaintext password to store (defaults to "NONE" if empty).
        category (str): Category classification (defaults to "NONE" if empty).
        notes (str): Additional notes or remarks (defaults to "NONE" if empty).
        mode (str):
            - "new": Save as a new row.
            - "update": Update existing matching entry.
            - "save_as_new": Force append new row regardless of duplicates.
        file_path (Optional[Path]): Storage file path override.

    Returns:
        bool: True if operation succeeded.
    """
    target_path = ensure_excel_file_exists(file_path)
    wb = openpyxl.load_workbook(target_path)
    ws = wb.active

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    clean_site = site_name.strip() if site_name and site_name.strip() else "NONE"
    clean_user = username.strip() if username and username.strip() else "NONE"
    clean_pass = password.strip() if password and password.strip() else "NONE"
    clean_cat = category.strip() if category and category.strip() else "NONE"
    clean_notes = notes.strip() if notes and notes.strip() else "NONE"

    if mode == "update":
        # Search for matching row and update password, category, notes + last updated date
        updated = False
        for row_idx in range(2, ws.max_row + 1):
            cell_site = str(ws.cell(row=row_idx, column=1).value or "").strip().lower()
            cell_user = str(ws.cell(row=row_idx, column=2).value or "").strip().lower()

            if cell_site == clean_site.lower() and cell_user == clean_user.lower():
                ws.cell(row=row_idx, column=3, value=clean_pass)
                if ws.max_column >= 7:
                    ws.cell(row=row_idx, column=4, value=clean_cat)
                    ws.cell(row=row_idx, column=5, value=clean_notes)
                    ws.cell(row=row_idx, column=7, value=now_str)
                else:
                    ws.cell(row=row_idx, column=5, value=now_str)
                updated = True
                break

        if not updated:
            ws.append([clean_site, clean_user, clean_pass, clean_cat, clean_notes, now_str, now_str])
    else:  # "new" or "save_as_new"
        ws.append([clean_site, clean_user, clean_pass, clean_cat, clean_notes, now_str, now_str])

    wb.save(target_path)
    wb.close()

    # Re-apply strict permissions
    apply_file_permissions(target_path)
    return True


def get_all_credentials(
    file_path: Optional[Path] = None, mask_passwords: bool = True
) -> List[Dict[str, str]]:
    """
    Retrieve all saved credentials from Excel storage.

    Args:
        file_path (Optional[Path]): Storage file path override.
        mask_passwords (bool): If True, passwords are returned as '••••••••'.

    Returns:
        List[Dict[str, str]]: List of credential dictionaries.
    """
    target_path = ensure_excel_file_exists(file_path)
    wb = openpyxl.load_workbook(target_path)
    ws = wb.active

    credentials = []
    for row in ws.iter_rows(min_row=2, values_only=True):
        if not row or row[0] is None:
            continue

        if len(row) >= 7:
            raw_site = str(row[0]).strip() if row[0] is not None and str(row[0]).strip() else "NONE"
            raw_user = str(row[1]).strip() if row[1] is not None and str(row[1]).strip() else "NONE"
            raw_pass = str(row[2]) if row[2] is not None and str(row[2]).strip() else "NONE"
            raw_cat = str(row[3]).strip() if row[3] is not None and str(row[3]).strip() else "NONE"
            raw_notes = str(row[4]).strip() if row[4] is not None and str(row[4]).strip() else "NONE"
            created_at = str(row[5]) if row[5] is not None else ""
            updated_at = str(row[6]) if row[6] is not None else ""
        else:
            raw_site = str(row[0]).strip() if row[0] is not None and str(row[0]).strip() else "NONE"
            raw_user = str(row[1]).strip() if len(row) > 1 and row[1] is not None and str(row[1]).strip() else "NONE"
            raw_pass = str(row[2]) if len(row) > 2 and row[2] is not None and str(row[2]).strip() else "NONE"
            raw_cat = "NONE"
            raw_notes = "NONE"
            created_at = str(row[3]) if len(row) > 3 and row[3] is not None else ""
            updated_at = str(row[4]) if len(row) > 4 and row[4] is not None else ""

        display_pass = "••••••••" if (mask_passwords and raw_pass != "NONE") else raw_pass

        credentials.append({
            "site_name": raw_site,
            "username": raw_user,
            "password": display_pass,
            "raw_password": raw_pass,
            "category": raw_cat,
            "notes": raw_notes,
            "date_created": created_at,
            "last_updated": updated_at,
        })

    wb.close()
    return credentials


from difflib import SequenceMatcher


def search_credentials(
    query: str, file_path: Optional[Path] = None, mask_passwords: bool = True
) -> List[Dict[str, str]]:
    """
    Intelligent fuzzy & partial search across Service Name, Username, Category, and Notes.

    Implements tiered match scoring:
      - Tier 1: Exact match in Service Name or Username (Score: 100)
      - Tier 2: Prefix match in Service, Username, Category, or Notes (Score: 75 - 85)
      - Tier 3: Substring match anywhere across fields (Score: 55 - 65)
      - Tier 4: Typo-tolerant fuzzy match using difflib.SequenceMatcher (Score: 30 - 50)

    Args:
        query (str): Search term.
        file_path (Optional[Path]): Storage file path override.
        mask_passwords (bool): If True, mask password in returned results.

    Returns:
        List[Dict[str, str]]: List of matching credential dictionaries sorted by score descending.
    """
    all_creds = get_all_credentials(file_path=file_path, mask_passwords=mask_passwords)
    q = query.strip().lower()

    if not q:
        return all_creds

    scored_results = []
    for cred in all_creds:
        site = cred.get("site_name", "").strip().lower()
        user = cred.get("username", "").strip().lower()
        cat = cred.get("category", "").strip().lower()
        notes = cred.get("notes", "").strip().lower()

        score = 0

        # Tier 1: Exact match in Service Name or Username
        if q == site or q == user:
            score = 100
        # Tier 2: Prefix match
        elif site.startswith(q) or user.startswith(q):
            score = 85
        elif cat.startswith(q) or notes.startswith(q):
            score = 75
        # Tier 3: Substring match anywhere
        elif q in site or q in user:
            score = 65
        elif q in cat or q in notes:
            score = 55
        # Tier 4: Typo-tolerant fuzzy match
        else:
            ratios = [
                SequenceMatcher(None, q, site).ratio(),
                SequenceMatcher(None, q, user).ratio(),
                SequenceMatcher(None, q, cat).ratio(),
                SequenceMatcher(None, q, notes).ratio(),
            ]
            max_r = max(ratios)
            if max_r >= 0.6:
                score = int(max_r * 50)

        if score > 0:
            item_copy = dict(cred)
            item_copy["match_score"] = score
            scored_results.append(item_copy)

    # Sort results by match_score in descending order
    scored_results.sort(key=lambda x: x["match_score"], reverse=True)
    return scored_results


def update_credential(
    old_site: str,
    old_user: str,
    new_site: str,
    new_user: str,
    new_pass: str,
    new_cat: str = "NONE",
    new_notes: str = "NONE",
    file_path: Optional[Path] = None,
) -> bool:
    """
    Update an existing credential entry (allowing modifications to site name or username).

    Args:
        old_site (str): Original site name.
        old_user (str): Original username.
        new_site (str): New site name.
        new_user (str): New username.
        new_pass (str): New password.
        new_cat (str): New category.
        new_notes (str): New notes.
        file_path (Optional[Path]): Storage file path override.

    Returns:
        bool: True if entry was found and updated.
    """
    target_path = ensure_excel_file_exists(file_path)
    wb = openpyxl.load_workbook(target_path)
    ws = wb.active

    clean_old_site = old_site.strip().lower()
    clean_old_user = old_user.strip().lower()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    updated = False
    for row_idx in range(2, ws.max_row + 1):
        cell_site = str(ws.cell(row=row_idx, column=1).value or "").strip().lower()
        cell_user = str(ws.cell(row=row_idx, column=2).value or "").strip().lower()

        if cell_site == clean_old_site and cell_user == clean_old_user:
            ws.cell(row=row_idx, column=1, value=new_site.strip() if new_site and new_site.strip() else "NONE")
            ws.cell(row=row_idx, column=2, value=new_user.strip() if new_user and new_user.strip() else "NONE")
            ws.cell(row=row_idx, column=3, value=new_pass.strip() if new_pass and new_pass.strip() else "NONE")
            if ws.max_column >= 7:
                ws.cell(row=row_idx, column=4, value=new_cat.strip() if new_cat and new_cat.strip() else "NONE")
                ws.cell(row=row_idx, column=5, value=new_notes.strip() if new_notes and new_notes.strip() else "NONE")
                ws.cell(row=row_idx, column=7, value=now_str)
            else:
                ws.cell(row=row_idx, column=5, value=now_str)
            updated = True
            break

    if updated:
        wb.save(target_path)
        wb.close()
        apply_file_permissions(target_path)
        return True

    wb.close()
    return False


def get_unmasked_password(
    site_name: str, username: str, file_path: Optional[Path] = None
) -> Optional[str]:
    """
    Retrieve the unmasked plaintext password for a specific site and username.

    Args:
        site_name (str): Site name.
        username (str): Username.
        file_path (Optional[Path]): Storage file path override.

    Returns:
        Optional[str]: Plaintext password string, or None if not found.
    """
    all_creds = get_all_credentials(file_path=file_path, mask_passwords=False)
    clean_site = site_name.strip().lower()
    clean_user = username.strip().lower()

    for cred in all_creds:
        if cred["site_name"].lower() == clean_site and cred["username"].lower() == clean_user:
            return cred["raw_password"]

    return None


def delete_credential(
    site_name: str, username: str, file_path: Optional[Path] = None
) -> bool:
    """
    Delete a credential matching Site Name and Username.

    Args:
        site_name (str): Site name.
        username (str): Username.
        file_path (Optional[Path]): Storage file path override.

    Returns:
        bool: True if entry was found and deleted, False otherwise.
    """
    target_path = ensure_excel_file_exists(file_path)
    wb = openpyxl.load_workbook(target_path)
    ws = wb.active

    clean_site = site_name.strip().lower()
    clean_user = username.strip().lower()

    row_to_delete = None
    for row_idx in range(2, ws.max_row + 1):
        cell_site = str(ws.cell(row=row_idx, column=1).value or "").strip().lower()
        cell_user = str(ws.cell(row=row_idx, column=2).value or "").strip().lower()

        if cell_site == clean_site and cell_user == clean_user:
            row_to_delete = row_idx
            break

    if row_to_delete is not None:
        ws.delete_rows(row_to_delete)
        wb.save(target_path)
        wb.close()
        apply_file_permissions(target_path)
        return True

    wb.close()
    return False
