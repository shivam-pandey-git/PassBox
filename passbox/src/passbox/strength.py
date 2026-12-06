"""
Password strength checker module for PassBox.

Evaluates password strength based on length, character diversity, and simple
pattern penalties using straightforward if/else logic.
"""

import math
import string
from typing import List, Dict, Any

# Common weak patterns to penalize
COMMON_WEAK_PATTERNS = [
    "1234", "abcd", "qwerty", "password", "admin", "letmein", "master", "1111", "welcome"
]

SYMBOL_CHARSET = string.punctuation + "!@#$%^&*()_+-=[]{}|;:,.<>?"


def evaluate_password_strength(password: str) -> Dict[str, Any]:
    """
    Evaluate the strength of a password string.

    Args:
        password (str): Password string to analyze.

    Returns:
        dict: Evaluation dictionary containing:
            - 'score' (int): Calculated strength score (0 to 100).
            - 'rating' (str): Rating text ('WEAK', 'MEDIUM', 'STRONG', 'VERY STRONG').
            - 'entropy' (float): Estimated bit entropy based on active character pools.
            - 'suggestions' (list of str): Actionable advice to improve strength.
            - 'details' (dict): Breakdown of checks and character counts.
    """
    score = 0
    suggestions: List[str] = []

    # 1. Analyze password composition using simple python checks
    password_len = len(password)
    lowercase_count = sum(1 for char in password if char in string.ascii_lowercase)
    uppercase_count = sum(1 for char in password if char in string.ascii_uppercase)
    numbers_count = sum(1 for char in password if char in string.digits)
    symbols_count = sum(1 for char in password if char in SYMBOL_CHARSET)

    has_lowercase = lowercase_count > 0
    has_uppercase = uppercase_count > 0
    has_numbers = numbers_count > 0
    has_symbols = symbols_count > 0

    # 2. Length scoring (Max 35 points)
    if password_len < 8:
        score += 5
        suggestions.append("Increase password length to at least 8 characters (12+ recommended).")
    elif 8 <= password_len < 12:
        score += 15
        suggestions.append("Consider lengthening your password to 12 or more characters.")
    elif 12 <= password_len < 16:
        score += 25
    else:  # 16+ characters
        score += 35

    # 3. Character diversity scoring (Max 65 points)
    if has_lowercase:
        score += 15
    else:
        suggestions.append("Add lowercase letters (a-z).")

    if has_uppercase:
        score += 15
    else:
        suggestions.append("Add uppercase letters (A-Z).")

    if has_numbers:
        score += 15
    else:
        suggestions.append("Add numerical digits (0-9).")

    if has_symbols:
        score += 20
    else:
        suggestions.append("Add special symbols (e.g. !@#$%).")

    # 4. Penalty checks for repetitive or weak patterns
    # Check for 3+ consecutive identical characters (e.g. "aaa", "111")
    has_repetition = False
    for i in range(len(password) - 2):
        if password[i] == password[i + 1] == password[i + 2]:
            has_repetition = True
            break

    if has_repetition:
        score = max(0, score - 15)
        suggestions.append("Avoid consecutive repeated characters (e.g. 'aaa' or '111').")

    # Check for common weak substring patterns
    password_lower = password.lower()
    has_weak_pattern = any(pattern in password_lower for pattern in COMMON_WEAK_PATTERNS)
    if has_weak_pattern:
        score = max(0, score - 25)
        suggestions.append("Avoid common dictionary words or simple sequences (e.g. '1234', 'qwerty').")

    # Clamp final score between 0 and 100
    final_score = max(0, min(100, score))

    # 5. Determine qualitative rating based on final score
    if final_score < 40:
        rating = "WEAK"
    elif 40 <= final_score < 65:
        rating = "MEDIUM"
    elif 65 <= final_score < 85:
        rating = "STRONG"
    else:
        rating = "VERY STRONG"

    # Estimate bit entropy from effective character pool size
    pool_size = 0
    if has_lowercase:
        pool_size += len(string.ascii_lowercase)
    if has_uppercase:
        pool_size += len(string.ascii_uppercase)
    if has_numbers:
        pool_size += len(string.digits)
    if has_symbols:
        pool_size += len(set(SYMBOL_CHARSET))
    if pool_size == 0 and password_len > 0:
        pool_size = max(1, len(set(password)))
    entropy = round(password_len * math.log2(pool_size), 1) if (password_len > 0 and pool_size > 1) else 0.0

    # Detail breakdown
    details = {
        "length": password_len,
        "has_lowercase": has_lowercase,
        "has_uppercase": has_uppercase,
        "has_numbers": has_numbers,
        "has_symbols": has_symbols,
        "lowercase": lowercase_count,
        "uppercase": uppercase_count,
        "numbers": numbers_count,
        "symbols": symbols_count,
    }

    return {
        "score": final_score,
        "rating": rating,
        "entropy": entropy,
        "suggestions": suggestions,
        "details": details,
    }
