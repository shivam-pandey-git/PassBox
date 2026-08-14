"""
Unit tests for the password strength checker (`src/passbox/strength.py`).
"""

from passbox.strength import evaluate_password_strength


def test_weak_passwords():
    """Test evaluation of weak passwords."""
    weak_cases = ["12345", "password", "abc", "qwerty"]
    for pwd in weak_cases:
        res = evaluate_password_strength(pwd)
        assert res["rating"] in ["WEAK", "MEDIUM"]
        assert isinstance(res["score"], int)
        assert len(res["suggestions"]) > 0


def test_medium_passwords():
    """Test evaluation of medium strength passwords."""
    res = evaluate_password_strength("MyPass123")
    assert res["rating"] in ["MEDIUM", "STRONG"]
    assert res["details"]["has_uppercase"] is True
    assert res["details"]["has_lowercase"] is True
    assert res["details"]["has_numbers"] is True


def test_very_strong_passwords():
    """Test evaluation of very strong complex passwords."""
    strong_pwd = "Xk8#pL2!qR9@mT7$"
    res = evaluate_password_strength(strong_pwd)
    assert res["rating"] == "VERY STRONG"
    assert res["score"] >= 85
    assert res["details"]["length"] == 16
    assert res["details"]["has_lowercase"] is True
    assert res["details"]["has_uppercase"] is True
    assert res["details"]["has_numbers"] is True
    assert res["details"]["has_symbols"] is True


def test_repetition_penalty():
    """Test that repeated consecutive characters incur a penalty."""
    normal_res = evaluate_password_strength("Abc123!@#XyZ")
    repeated_res = evaluate_password_strength("aaa123!@#XyZ")
    assert repeated_res["score"] < normal_res["score"]
