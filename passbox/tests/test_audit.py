"""
Unit tests for PassBox Security Audit module (`src/passbox/audit.py`).
"""

import pytest
from passbox.audit import audit_vault


def test_audit_empty_vault():
    """Test auditing an empty list of credentials."""
    res = audit_vault([])
    assert res["total_credentials"] == 0
    assert res["security_score"] == 100
    assert res["grade"] == "A+"
    assert res["reused_count"] == 0


def test_audit_reused_and_weak_passwords():
    """Test detecting weak and reused passwords across vault entries."""
    creds = [
        {"site_name": "SiteA", "username": "user1", "raw_password": "password123"},
        {"site_name": "SiteB", "username": "user2", "raw_password": "password123"},
        {"site_name": "SiteC", "username": "user3", "raw_password": "NONE"},
        {"site_name": "SiteD", "username": "user4", "raw_password": "K8#vL9$mP2!qZ5@x"},
    ]

    res = audit_vault(creds)
    assert res["total_credentials"] == 4
    assert res["reused_count"] == 1  # 'password123' reused
    assert res["missing_count"] == 1  # 'NONE' missing
    assert len(res["issues"]) > 0
