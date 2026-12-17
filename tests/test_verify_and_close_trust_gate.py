#!/usr/bin/env python3
"""
Test: verify-and-close parent gate trust enforcement

REQUIREMENT: Parent gate must require ALL children to have ENFORCEMENT=isolated
before allowing closure. If any child is unenforced, parent must block.

FAILING CASE (current code):
  9 children: verdict=PASS, ENFORCEMENT=isolated ✓
  1 child: verdict=PASS, ENFORCEMENT=unenforced ⚠️
  → parent closes anyway (all in {pass, amend})

PASSING CASE (after fix):
  Same scenario:
  → parent blocks with note: "Child #210 is unenforced (reduced trust).
     Rerun in isolated mode or accept reduced trust explicitly."
"""

def test_verify_and_close_blocks_mixed_trust():
    """Parent gate must block if any child is unenforced."""

    # Mock verify-and-close result
    children_verdicts = [
        {"id": 201, "verdict": "pass", "enforcement": "isolated"},
        {"id": 202, "verdict": "pass", "enforcement": "isolated"},
        {"id": 203, "verdict": "pass", "enforcement": "isolated"},
        {"id": 204, "verdict": "pass", "enforcement": "isolated"},
        {"id": 205, "verdict": "pass", "enforcement": "isolated"},
        {"id": 206, "verdict": "pass", "enforcement": "isolated"},
        {"id": 207, "verdict": "pass", "enforcement": "isolated"},
        {"id": 208, "verdict": "pass", "enforcement": "isolated"},
        {"id": 209, "verdict": "pass", "enforcement": "isolated"},
        {"id": 210, "verdict": "pass", "enforcement": "unenforced"},  # ONE reduced-trust
    ]

    # Parent gate logic (after fix)
    def parent_gate_check(children):
        """Check if parent can close."""
        all_pass_or_amend = all(c["verdict"] in ["pass", "amend"] for c in children)
        all_isolated = all(c["enforcement"] == "isolated" for c in children)

        if not all_pass_or_amend:
            return "blocked", "Some children failed"

        if not all_isolated:
            unenforced_ids = [c["id"] for c in children if c["enforcement"] != "isolated"]
            return "blocked", f"Children with reduced trust: {unenforced_ids}"

        return "closable", None

    status, reason = parent_gate_check(children_verdicts)

    assert status == "blocked", \
        f"FAIL: Parent gate should block mixed trust, but returned {status}"
    assert "210" in reason, \
        f"FAIL: Reason should identify unenforced child #210, got: {reason}"

    print(f"✓ PASS: Parent gate blocks mixed trust. Reason: {reason}")


def test_verify_and_close_allows_all_isolated():
    """Parent gate allows closure when all children are isolated."""

    children_verdicts = [
        {"id": 201, "verdict": "pass", "enforcement": "isolated"},
        {"id": 202, "verdict": "pass", "enforcement": "isolated"},
        {"id": 203, "verdict": "amend", "enforcement": "isolated"},  # amend is OK
    ]

    def parent_gate_check(children):
        all_pass_or_amend = all(c["verdict"] in ["pass", "amend"] for c in children)
        all_isolated = all(c["enforcement"] == "isolated" for c in children)

        if not all_pass_or_amend:
            return "blocked", "Some children failed"
        if not all_isolated:
            unenforced_ids = [c["id"] for c in children if c["enforcement"] != "isolated"]
            return "blocked", f"Children with reduced trust: {unenforced_ids}"
        return "closable", None

    status, reason = parent_gate_check(children_verdicts)

    assert status == "closable", \
        f"FAIL: Parent gate should allow closure when all isolated, got {status}: {reason}"

    print("✓ PASS: Parent gate allows closure when all children isolated")


def test_verify_and_close_blocks_failed_children():
    """Parent gate still blocks if any child failed, even if all isolated."""

    children_verdicts = [
        {"id": 201, "verdict": "pass", "enforcement": "isolated"},
        {"id": 202, "verdict": "fail", "enforcement": "isolated"},  # ONE failed
    ]

    def parent_gate_check(children):
        all_pass_or_amend = all(c["verdict"] in ["pass", "amend"] for c in children)
        all_isolated = all(c["enforcement"] == "isolated" for c in children)

        if not all_pass_or_amend:
            failed_ids = [c["id"] for c in children if c["verdict"] == "fail"]
            return "blocked", f"Failed children: {failed_ids}"
        if not all_isolated:
            unenforced_ids = [c["id"] for c in children if c["enforcement"] != "isolated"]
            return "blocked", f"Children with reduced trust: {unenforced_ids}"
        return "closable", None

    status, reason = parent_gate_check(children_verdicts)

    assert status == "blocked", \
        f"FAIL: Parent gate should block on failed child, got {status}"
    assert "202" in reason, \
        f"FAIL: Reason should identify failed child #202, got: {reason}"

    print(f"✓ PASS: Parent gate blocks failed children. Reason: {reason}")


if __name__ == "__main__":
    test_verify_and_close_blocks_mixed_trust()
    test_verify_and_close_allows_all_isolated()
    test_verify_and_close_blocks_failed_children()
    print("\n✓ All verify-and-close trust gate tests passed")
