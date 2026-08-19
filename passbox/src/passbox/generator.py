"""
Cryptographically secure password generator module for PassBox.

Uses Python's standard `secrets` library and `string` module to generate strong,
unpredictable random passwords with category enforcement and use-case presets.

Note: Python's `random` module is intentionally NOT used because it is not
cryptographically secure.
"""

import secrets
import string
from typing import List, Optional, Dict, Any
from passbox.config import DEFAULT_PASSWORD_LENGTH, MIN_PASSWORD_LENGTH, MAX_PASSWORD_LENGTH

# Character set definitions using Python standard string constants
LOWERCASE_CHARS = string.ascii_lowercase
UPPERCASE_CHARS = string.ascii_uppercase
DIGIT_CHARS = string.digits
SYMBOL_CHARS = "!@#$%^&*()_+-=[]{}|;:,.<>?"

# Special symbol character sets for specific presets
STANDARD_SYMBOLS = "!@#$%^&*"
BANK_SAFE_SYMBOLS = "@#$%*-_"

# Preset configurations for common use cases
PRESETS: Dict[str, Dict[str, Any]] = {
    "🌐 Social Media": {
        "length": 16,
        "include_lowercase": True,
        "include_uppercase": True,
        "include_numbers": True,
        "include_symbols": True,
        "symbols_set": STANDARD_SYMBOLS,
    },
    "🏦 Banking & Financial": {
        "length": 14,
        "include_lowercase": True,
        "include_uppercase": True,
        "include_numbers": True,
        "include_symbols": True,
        "symbols_set": BANK_SAFE_SYMBOLS,
    },
    "📧 Work & Email": {
        "length": 20,
        "include_lowercase": True,
        "include_uppercase": True,
        "include_numbers": True,
        "include_symbols": True,
        "symbols_set": SYMBOL_CHARS,
    },
    "💳 ATM / UPI / Other PINs": {
        "length": 4,
        "include_lowercase": False,
        "include_uppercase": False,
        "include_numbers": True,
        "include_symbols": False,
        "symbols_set": None,
    },
    "💻 Device": {
        "length": 12,
        "include_lowercase": True,
        "include_uppercase": True,
        "include_numbers": True,
        "include_symbols": False,
        "symbols_set": None,
    },
}


def generate_password(
    length: int = DEFAULT_PASSWORD_LENGTH,
    include_lowercase: bool = True,
    include_uppercase: bool = True,
    include_numbers: bool = True,
    include_symbols: bool = True,
    symbols_set: Optional[str] = None,
) -> str:
    """
    Generate a cryptographically secure random password.

    Args:
        length (int): Length of password to generate (between 4 and 128).
        include_lowercase (bool): Include lowercase letters (a-z).
        include_uppercase (bool): Include uppercase letters (A-Z).
        include_numbers (bool): Include digits (0-9).
        include_symbols (bool): Include special punctuation symbols.
        symbols_set (Optional[str]): Custom string of symbol characters to use if symbols are included.

    Returns:
        str: Generated random password.

    Raises:
        ValueError: If length is invalid or if no character categories are selected.
    """
    # 1. Validate length constraints
    if not (MIN_PASSWORD_LENGTH <= length <= MAX_PASSWORD_LENGTH):
        raise ValueError(
            f"Password length must be between {MIN_PASSWORD_LENGTH} and {MAX_PASSWORD_LENGTH} characters."
        )

    # 2. Build character pools and track guaranteed categories
    selected_pools: List[str] = []
    combined_pool: str = ""

    if include_lowercase:
        selected_pools.append(LOWERCASE_CHARS)
        combined_pool += LOWERCASE_CHARS

    if include_uppercase:
        selected_pools.append(UPPERCASE_CHARS)
        combined_pool += UPPERCASE_CHARS

    if include_numbers:
        selected_pools.append(DIGIT_CHARS)
        combined_pool += DIGIT_CHARS

    if include_symbols:
        active_symbols = symbols_set if symbols_set is not None else SYMBOL_CHARS
        selected_pools.append(active_symbols)
        combined_pool += active_symbols

    # Ensure at least one character category is enabled
    if not selected_pools or not combined_pool:
        raise ValueError("At least one character category must be selected.")

    # 3. Category Enforcement:
    # Pick at least 1 character from EACH selected category to guarantee inclusion
    password_chars: List[str] = []
    for pool in selected_pools:
        # Use secrets.choice for cryptographically secure selection
        password_chars.append(secrets.choice(pool))

    # 4. Fill remaining password length from the combined character pool
    remaining_length = length - len(password_chars)
    for _ in range(remaining_length):
        password_chars.append(secrets.choice(combined_pool))

    # 5. Cryptographically shuffle character order (Fisher-Yates shuffle using secrets.randbelow)
    # This prevents guaranteed characters from always appearing at fixed initial indices
    for i in range(len(password_chars) - 1, 0, -1):
        # Pick a random index j such that 0 <= j <= i
        j = secrets.randbelow(i + 1)
        # Swap elements at index i and index j
        password_chars[i], password_chars[j] = password_chars[j], password_chars[i]

    # 6. Join list of characters into final password string
    return "".join(password_chars)


def generate_preset_password(preset_name: str) -> str:
    """
    Generate a password based on a pre-defined use case preset.

    Supported presets:
      - '🌐 Social Media' or 'social_media'
      - '🏦 Banking & Finance' or 'banking'
      - '💻 Device PIN' or 'device_pin'
      - '📧 Work & Email' or 'work_email'

    Args:
        preset_name (str): The name or key of the preset to generate.

    Returns:
        str: Generated random password following preset requirements.

    Raises:
        ValueError: If the preset_name is invalid.
    """
    normalized_key = preset_name.strip()

    # Map friendly keys to preset dictionary keys
    key_mapping = {
        "social_media": "🌐 Social Media",
        "banking": "🏦 Banking & Financial",
        "banking_finance": "🏦 Banking & Financial",
        "🏦 Banking & Finance": "🏦 Banking & Financial",
        "work_email": "📧 Work & Email",
        "atm_upi_pin": "💳 ATM / UPI / Other PINs",
        "pin": "💳 ATM / UPI / Other PINs",
        "device": "💻 Device",
        "device_pin": "💻 Device",
        "💻 Device PIN": "💻 Device",
    }

    target_key = key_mapping.get(normalized_key, normalized_key)

    if target_key not in PRESETS:
        valid_options = ", ".join(PRESETS.keys())
        raise ValueError(f"Unknown preset '{preset_name}'. Choose from: {valid_options}")

    preset_config = PRESETS[target_key]
    return generate_password(
        length=preset_config["length"],
        include_lowercase=preset_config["include_lowercase"],
        include_uppercase=preset_config["include_uppercase"],
        include_numbers=preset_config["include_numbers"],
        include_symbols=preset_config["include_symbols"],
        symbols_set=preset_config["symbols_set"],
    )

