"""
Unit tests for the password generator module (`src/passbox/generator.py`).
"""

import string
import pytest
from passbox.generator import (
    generate_password,
    generate_preset_password,
    PRESETS,
    LOWERCASE_CHARS,
    UPPERCASE_CHARS,
    DIGIT_CHARS,
    SYMBOL_CHARS,
    STANDARD_SYMBOLS,
    BANK_SAFE_SYMBOLS,
)


def test_default_password_length():
    """Test that default password length is 16 characters."""
    password = generate_password()
    assert len(password) == 16


@pytest.mark.parametrize("length", [4, 6, 8, 10, 12, 14, 16, 20, 24, 32, 64, 128])
def test_custom_valid_lengths(length):
    """Test that valid custom lengths generate exact output lengths."""
    password = generate_password(length=length)
    assert len(password) == length


@pytest.mark.parametrize("invalid_length", [0, 1, 2, 3, 129, 200, -10])
def test_invalid_lengths_raise_value_error(invalid_length):
    """Test that invalid lengths outside 4..128 range raise ValueError."""
    with pytest.raises(ValueError, match="Password length must be between 4 and 128"):
        generate_password(length=invalid_length)


def test_category_enforcement():
    """
    Test category enforcement:
    When all categories are enabled, generated password MUST contain at least one
    character from every category.
    """
    for _ in range(50):
        password = generate_password(length=16)
        assert any(c in LOWERCASE_CHARS for c in password), "Missing lowercase char"
        assert any(c in UPPERCASE_CHARS for c in password), "Missing uppercase char"
        assert any(c in DIGIT_CHARS for c in password), "Missing digit char"
        assert any(c in SYMBOL_CHARS for c in password), "Missing symbol char"


def test_disable_categories():
    """Test disabling specific character categories."""
    password = generate_password(
        length=20,
        include_lowercase=True,
        include_uppercase=False,
        include_numbers=False,
        include_symbols=False,
    )
    assert all(c in LOWERCASE_CHARS for c in password)
    assert not any(c in UPPERCASE_CHARS for c in password)
    assert not any(c in DIGIT_CHARS for c in password)
    assert not any(c in SYMBOL_CHARS for c in password)


def test_no_category_selected_raises_error():
    """Test that turning off all character categories raises a ValueError."""
    with pytest.raises(ValueError, match="At least one character category must be selected"):
        generate_password(
            include_lowercase=False,
            include_uppercase=False,
            include_numbers=False,
            include_symbols=False,
        )


def test_randomness_uniqueness():
    """Test that multiple generated passwords are unique (not static)."""
    passwords = {generate_password() for _ in range(20)}
    assert len(passwords) == 20


# Preset Feature Tests


def test_preset_social_media():
    """Test Social Media preset generation settings."""
    password = generate_preset_password("🌐 Social Media")
    assert len(password) == 16
    assert any(c in LOWERCASE_CHARS for c in password)
    assert any(c in UPPERCASE_CHARS for c in password)
    assert any(c in DIGIT_CHARS for c in password)
    assert any(c in STANDARD_SYMBOLS for c in password)
    # Ensure no symbol outside standard symbols was used
    for c in password:
        if c in SYMBOL_CHARS:
            assert c in STANDARD_SYMBOLS


def test_preset_banking():
    """Test Banking & Financial preset generation settings."""
    password = generate_preset_password("🏦 Banking & Financial")
    assert len(password) == 14
    assert any(c in LOWERCASE_CHARS for c in password)
    assert any(c in UPPERCASE_CHARS for c in password)
    assert any(c in DIGIT_CHARS for c in password)
    assert any(c in BANK_SAFE_SYMBOLS for c in password)
    # Ensure no symbol outside bank-safe symbols was used
    for c in password:
        if c in SYMBOL_CHARS:
            assert c in BANK_SAFE_SYMBOLS


def test_preset_work_email():
    """Test Work & Email preset generation settings."""
    password = generate_preset_password("📧 Work & Email")
    assert len(password) == 20
    assert any(c in LOWERCASE_CHARS for c in password)
    assert any(c in UPPERCASE_CHARS for c in password)
    assert any(c in DIGIT_CHARS for c in password)
    assert any(c in SYMBOL_CHARS for c in password)


def test_preset_atm_upi_pin():
    """Test ATM / UPI / Other PINs preset generation settings."""
    password = generate_preset_password("💳 ATM / UPI / Other PINs")
    assert len(password) == 4
    assert all(c in DIGIT_CHARS for c in password)
    assert not any(c in LOWERCASE_CHARS for c in password)
    assert not any(c in UPPERCASE_CHARS for c in password)
    assert not any(c in SYMBOL_CHARS for c in password)


def test_preset_device():
    """Test Device preset generation settings."""
    password = generate_preset_password("💻 Device")
    assert len(password) == 12
    assert any(c in LOWERCASE_CHARS for c in password)
    assert any(c in UPPERCASE_CHARS for c in password)
    assert any(c in DIGIT_CHARS for c in password)
    assert not any(c in SYMBOL_CHARS for c in password)


@pytest.mark.parametrize("preset_key", ["social_media", "banking", "work_email", "pin", "device", "device_pin"])
def test_preset_short_keys(preset_key):
    """Test generating preset passwords using short text keys."""
    password = generate_preset_password(preset_key)
    assert isinstance(password, str)
    assert len(password) > 0


def test_invalid_preset_raises_value_error():
    """Test that an invalid preset name raises ValueError."""
    with pytest.raises(ValueError, match="Unknown preset"):
        generate_preset_password("Invalid Preset Name")


# Custom Flow Tests


def test_custom_strength_high():
    """Test Custom High Strength setting (Upper, Lower, Numbers, Symbols)."""
    password = generate_password(
        length=12,
        include_lowercase=True,
        include_uppercase=True,
        include_numbers=True,
        include_symbols=True,
    )
    assert len(password) == 12
    assert any(c in LOWERCASE_CHARS for c in password)
    assert any(c in UPPERCASE_CHARS for c in password)
    assert any(c in DIGIT_CHARS for c in password)
    assert any(c in SYMBOL_CHARS for c in password)


def test_custom_strength_medium():
    """Test Custom Medium Strength setting (Upper, Lower, Numbers, No Symbols)."""
    for _ in range(20):
        password = generate_password(
            length=12,
            include_lowercase=True,
            include_uppercase=True,
            include_numbers=True,
            include_symbols=False,
        )
        assert len(password) == 12
        assert any(c in LOWERCASE_CHARS for c in password)
        assert any(c in UPPERCASE_CHARS for c in password)
        assert any(c in DIGIT_CHARS for c in password)
        assert not any(c in SYMBOL_CHARS for c in password)


def test_custom_strength_low():
    """Test Custom Low Strength setting (Lower, Numbers only, No Upper/Symbols)."""
    for _ in range(20):
        password = generate_password(
            length=12,
            include_lowercase=True,
            include_uppercase=False,
            include_numbers=True,
            include_symbols=False,
        )
        assert len(password) == 12
        assert any(c in LOWERCASE_CHARS for c in password)
        assert any(c in DIGIT_CHARS for c in password)
        assert not any(c in UPPERCASE_CHARS for c in password)
        assert not any(c in SYMBOL_CHARS for c in password)


def test_custom_symbols_set_argument():
    """Test passing a custom symbols string to generate_password."""
    custom_syms = "#$"
    for _ in range(20):
        password = generate_password(
            length=15,
            include_lowercase=True,
            include_uppercase=True,
            include_numbers=True,
            include_symbols=True,
            symbols_set=custom_syms,
        )
        assert any(c in custom_syms for c in password)
        for c in password:
            if c not in LOWERCASE_CHARS and c not in UPPERCASE_CHARS and c not in DIGIT_CHARS:
                assert c in custom_syms
