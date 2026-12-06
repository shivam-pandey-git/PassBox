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


def test_audit_modal_flow_uses_real_audit_fields(monkeypatch):
    """Test that _handle_security_audit_flow displays real audit_vault metrics."""
    from passbox import excel_storage
    from passbox.ui import app as ui_app
    from passbox.ui.flows import _handle_security_audit_flow, format_audit_modal_lines

    sample_creds = [
        {"site_name": "SiteA", "username": "user1", "raw_password": "password123"},
        {"site_name": "SiteB", "username": "user2", "raw_password": "password123"},
        {"site_name": "SiteC", "username": "user3", "raw_password": "NONE"},
    ]
    audit_res = audit_vault(sample_creds)
    lines = format_audit_modal_lines(audit_res, fallback_total=len(sample_creds))
    joined = "\n".join(lines)

    assert f"Total Accounts Audited : {audit_res['total_credentials']}" in joined
    assert f"Vault Health Score     : {audit_res['security_score']}/100" in joined
    assert f"Weak Passwords Found   : {audit_res['weak_count']}" in joined
    assert f"Reused Passwords Found : {audit_res['reused_count']}" in joined
    assert f"Missing Passwords      : {audit_res['missing_count']}" in joined
    assert "100/100" not in joined

    captured = {}
    monkeypatch.setattr(excel_storage, "get_all_credentials", lambda mask_passwords=False: sample_creds)
    monkeypatch.setattr(
        ui_app,
        "show_notice_modal_screen",
        lambda **kwargs: captured.update(kwargs),
    )

    _handle_security_audit_flow()
    modal_text = "\n".join(captured["message_lines"])
    assert f"{audit_res['security_score']}/100" in modal_text
    assert f"Weak Passwords Found   : {audit_res['weak_count']}" in modal_text
