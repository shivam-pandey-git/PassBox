"""
PassBox Security Audit Module.

Analyzes stored vault credentials to detect weak passwords, reused passwords,
and missing passwords, providing an overall security score and grade.
"""

from typing import List, Dict, Any
from collections import Counter
from passbox.strength import evaluate_password_strength


def audit_vault(credentials: List[Dict[str, str]]) -> Dict[str, Any]:
    """
    Perform a security audit on a list of unmasked vault credentials.

    Args:
        credentials (List[Dict[str, str]]): List of credentials with 'raw_password'.

    Returns:
        Dict[str, Any]: Audit summary including score, grade, and flagged issues.
    """
    if not credentials:
        return {
            "total_credentials": 0,
            "security_score": 100,
            "grade": "A+",
            "reused_count": 0,
            "weak_count": 0,
            "missing_count": 0,
            "issues": [],
            "reused_passwords": {},
        }

    total = len(credentials)
    weak_count = 0
    missing_count = 0
    issues = []

    # Frequency counter for password reuse detection
    pass_counts = Counter(
        c["raw_password"] for c in credentials
        if c.get("raw_password") and c["raw_password"] != "NONE"
    )

    reused_passwords = {pwd: cnt for pwd, cnt in pass_counts.items() if cnt > 1}
    reused_count = sum(reused_passwords.values())

    score_deductions = 0

    for c in credentials:
        site = c.get("site_name", "NONE")
        user = c.get("username", "NONE")
        raw_pass = c.get("raw_password", "NONE")

        c_issues = []

        # Check missing password
        if not raw_pass or raw_pass == "NONE":
            missing_count += 1
            c_issues.append("Missing password")
            score_deductions += 15
        else:
            # Check weak password
            strength_res = evaluate_password_strength(raw_pass)
            if strength_res["rating"] in ["WEAK", "MEDIUM"] or strength_res["score"] < 60:
                weak_count += 1
                c_issues.append(f"Weak/Medium password ({strength_res['rating']})")
                score_deductions += 10

            # Check password reuse
            if pass_counts[raw_pass] > 1:
                c_issues.append(f"Reused across {pass_counts[raw_pass]} accounts")
                score_deductions += 12

        if c_issues:
            issues.append({
                "site_name": site,
                "username": user,
                "issues": c_issues,
            })

    # Calculate overall security score (clamped between 0 and 100)
    base_score = 100 - min(80, score_deductions)
    if missing_count == total and total > 0:
        final_score = 0
    else:
        final_score = max(10, min(100, base_score))

    # Determine letter grade
    if final_score >= 90:
        grade = "A"
    elif final_score >= 75:
        grade = "B"
    elif final_score >= 60:
        grade = "C"
    elif final_score >= 40:
        grade = "D"
    else:
        grade = "F"

    return {
        "total_credentials": total,
        "security_score": final_score,
        "grade": grade,
        "reused_count": len(reused_passwords),
        "weak_count": weak_count,
        "missing_count": missing_count,
        "issues": issues,
        "reused_passwords": reused_passwords,
    }
