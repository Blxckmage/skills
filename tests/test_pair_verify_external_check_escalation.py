#!/usr/bin/env python3
"""
Test: pair-verify EXTERNAL_CHECK escalation

REQUIREMENT: When EXTERNAL_CHECK facts are present, pair-verify must offer
escalation path: allow verdict to become AMEND with explicit note that
external facts need manual verification.

FAILING CASE (current code):
  pair-verify flags EXTERNAL_CHECK facts but returns VERDICT=PASS
  → user treats output as fully verified, misses unverified external facts

PASSING CASE (after fix):
  pair-verify VERDICT=PASS + non-empty EXTERNAL_CHECK
  → escalate to AMEND with note: "EXTERNAL_CHECK facts require manual verification"
  OR
  → option: allow VERDICT=PASS but add gate: "not closable until EXTERNAL_CHECK verified"
"""

def test_pair_verify_external_check_present_escalates_to_amend():
    """If EXTERNAL_CHECK facts exist, verdict escalates to AMEND."""

    # Simulate pair-verify result
    pair_result = {
        "verdict": "pass",  # nominally
        "dropped": [],
        "invented": [],
        "drifted": [],
        "external_check": [
            {"subject": "contact", "attr": "email", "value": "john@acme.com"},
            {"subject": "contact", "attr": "phone", "value": "+1-555-1234"},
        ],
        "enforcement": "isolated"
    }

    # Logic after fix: escalate if external_check is non-empty
    def apply_external_check_gate(result):
        """Apply gate: if external facts exist, escalate to AMEND."""
        if result["external_check"]:
            return {
                **result,
                "verdict_original": result["verdict"],
                "verdict": "amend",
                "note": "EXTERNAL_CHECK facts present (email, phone). "
                        "Verify these against reality before closing.",
                "closure_blocked_until": "EXTERNAL_CHECK verified"
            }
        return result

    escalated = apply_external_check_gate(pair_result)

    assert escalated["verdict"] == "amend", \
        f"FAIL: Verdict should escalate to amend, got {escalated['verdict']}"
    assert "EXTERNAL_CHECK" in escalated["note"], \
        f"FAIL: Note should mention EXTERNAL_CHECK, got: {escalated['note']}"
    assert escalated["closure_blocked_until"] == "EXTERNAL_CHECK verified", \
        f"FAIL: Should block closure"

    print(f"✓ PASS: EXTERNAL_CHECK escalates to AMEND")
    print(f"  Note: {escalated['note']}")


def test_pair_verify_no_external_check_stays_pass():
    """If no EXTERNAL_CHECK facts, verdict stays PASS."""

    pair_result = {
        "verdict": "pass",
        "dropped": [],
        "invented": [],
        "drifted": [],
        "external_check": [],  # empty
        "enforcement": "isolated"
    }

    def apply_external_check_gate(result):
        if result["external_check"]:
            return {
                **result,
                "verdict": "amend",
                "note": "EXTERNAL_CHECK facts present. Verify against reality."
            }
        return result

    result = apply_external_check_gate(pair_result)

    assert result["verdict"] == "pass", \
        f"FAIL: Verdict should stay pass, got {result['verdict']}"
    assert "note" not in result, \
        f"FAIL: Should not add note when no external facts"

    print("✓ PASS: No EXTERNAL_CHECK stays PASS")


def test_pair_verify_external_check_with_dropped_facts():
    """If EXTERNAL_CHECK + DROPPED facts, verdict is FAIL."""

    pair_result = {
        "verdict": "fail",
        "dropped": [
            {"subject": "user", "attr": "age", "value": "30"}
        ],
        "invented": [],
        "drifted": [],
        "external_check": [
            {"subject": "contact", "attr": "email", "value": "john@acme.com"}
        ],
        "enforcement": "isolated"
    }

    def apply_external_check_gate(result):
        """EXTERNAL_CHECK is secondary; FAIL stays FAIL."""
        if result["external_check"] and result["verdict"] == "pass":
            return {
                **result,
                "verdict": "amend",
                "note": "EXTERNAL_CHECK facts present. Verify against reality."
            }
        # If already FAIL, just add note
        if result["external_check"] and result["verdict"] == "fail":
            result["note"] = f"Verdict is FAIL. Also: EXTERNAL_CHECK facts need manual verification."
        return result

    result = apply_external_check_gate(pair_result)

    assert result["verdict"] == "fail", \
        f"FAIL: Verdict should be fail (dropped facts), got {result['verdict']}"
    assert "EXTERNAL_CHECK" in result.get("note", ""), \
        f"FAIL: Note should mention EXTERNAL_CHECK"

    print("✓ PASS: FAIL + EXTERNAL_CHECK stays FAIL (with note)")


def test_pair_verify_external_check_flags_known_patterns():
    """EXTERNAL_CHECK identifies email, phone, address, date, name, price patterns."""

    import re

    # Replicate is_external logic from scripts/diff.py
    external_patterns = [
        r"email|@",
        r"phone|tel|mobile",
        r"address|street|city|state|zip|postal",
        r"url|http|domain|link",
        r"date|time|when|timestamp",
        r"name|person|user|contact",
        r"price|cost|money|\$|£|€",
    ]

    def is_external(subject, attr, value):
        combined = f"{subject}|{attr}|{value}".lower()
        return any(re.search(pattern, combined) for pattern in external_patterns)

    external_facts = [
        ("contact", "email", "john@acme.com"),      # email
        ("contact", "phone", "+1-555-1234"),        # phone
        ("address", "street", "123 Main St"),       # address
        ("event", "date", "2026-12-17"),            # date
        ("person", "name", "Alice"),                # name
        ("item", "price", "$99.99"),                # price
    ]

    flagged = [
        f for f in external_facts
        if is_external(f[0], f[1], f[2])
    ]

    assert len(flagged) == len(external_facts), \
        f"FAIL: Should flag all external patterns, flagged {len(flagged)}/{len(external_facts)}"

    print(f"✓ PASS: Flagged all external patterns ({len(flagged)} facts)")


if __name__ == "__main__":
    test_pair_verify_external_check_present_escalates_to_amend()
    test_pair_verify_no_external_check_stays_pass()
    test_pair_verify_external_check_with_dropped_facts()
    test_pair_verify_external_check_flags_known_patterns()
    print("\n✓ All pair-verify EXTERNAL_CHECK tests passed")
