"""
Password strength checker module for PassBox.

Evaluates password strength based on length, character diversity, and simple
pattern penalties using straightforward if/else logic.
"""

import string
from typing import List, Dict, Any

# Common weak patterns to penalize
COMMON_WEAK_PATTERNS = [
    "1234", "abcd", "qwerty", "password", "admin", "letmein", "master", "1111", "welcome"
]


def evaluate_password_strength(password: str) -> Dict[str, Any]:
    """
    Evaluate the strength of a password string.

    Args:
        password (str): Password string to analyze.

    Returns:
        dict: Evaluation dictionary containing:
            - 'score' (int): Calculated strength score (0 to 100).
            - 'rating' (str): Rating text ('WEAK', 'MEDIUM', 'STRONG', 'VERY STRONG').
            - 'suggestions' (list of str): Actionable advice to improve strength.
            - 'details' (dict): Breakdown of checks (length, has_lower, has_upper, has_number, has_symbol).
    """
    score = 0
    suggestions: List[str] = []

    # 1. Analyze password composition using simple python checks
    password_len = len(password)
    has_lowercase = any(char in string.ascii_lowercase for char in password)
    has_uppercase = any(char in string.ascii_uppercase for char in password)
    has_numbers = any(char in string.digits for char in password)
    has_symbols = any(char in string.punctuation or char in "!@#$%^&*()_+-=[]{}|;:,.<>?" for char in password)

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

    # Detail breakdown
    details = {
        "length": password_len,
        "has_lowercase": has_lowercase,
        "has_uppercase": has_uppercase,
        "has_numbers": has_numbers,
        "has_symbols": has_symbols,
    }

    return {
        "score": final_score,
        "rating": rating,
        "suggestions": suggestions,
        "details": details,
    }
