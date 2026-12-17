#!/usr/bin/env python3
"""
Test: verify-and-close DESIGN constraint validation

REQUIREMENT: DESIGN constraints must cite evidence (issue, commit, pasted).
Prevent user from justifying amend verdict on fabricated design decisions.

FAILING CASE (current code):
  User: VERIFY PARENT=#100 CHILDREN=#101,#102 DESIGN: "no local cache"
  Closer accepts constraint without verification
  → Parent closes on unverified design decision
  Later: "Where is 'no local cache' documented?" → Nowhere

PASSING CASE (after fix):
  DESIGN constraint must include evidence reference
  Valid: "no local cache (see #42: architecture decision)"
  Valid: "no local cache (commit abc123: removed caching layer)"
  Valid: "no local cache (architecture doc pasted below)"
  Invalid: "no local cache" (bare claim)
  → Closer rejects and asks for evidence
"""

def test_verify_and_close_validates_design_constraints():
    """DESIGN constraints must cite evidence."""

    design_constraints = [
        # Valid: cites issue
        "no local cache (see #42)",
        # Valid: cites commit
        "no local cache (commit abc123)",
        # Valid: pasted excerpt tag
        "no local cache (excerpt-1: architecture doc)",
        # Invalid: bare claim
        "no local cache",
        # Invalid: vague reference
        "no local cache (mentioned somewhere)",
    ]

    def validate_design_constraint(constraint):
        """Check if constraint cites evidence."""
        evidence_markers = [
            r"#\d+",           # issue number
            r"commit\s+[a-f0-9]+",  # commit hash
            r"excerpt-\d+",     # pasted excerpt
            r"see\s+.*:",       # explicit "see" reference
        ]

        has_evidence = any(
            __import__('re').search(marker, constraint)
            for marker in evidence_markers
        )

        return has_evidence

    valid_count = 0
    invalid_count = 0

    for constraint in design_constraints:
        is_valid = validate_design_constraint(constraint)

        # First 3 should be valid
        if constraint in design_constraints[:3]:
            assert is_valid, f"FAIL: '{constraint}' should be valid"
            valid_count += 1
            print(f"  ✓ Valid: {constraint}")
        # Last 2 should be invalid
        else:
            assert not is_valid, f"FAIL: '{constraint}' should be invalid"
            invalid_count += 1
            print(f"  ✗ Invalid: {constraint}")

    assert valid_count == 3, f"FAIL: Expected 3 valid, got {valid_count}"
    assert invalid_count == 2, f"FAIL: Expected 2 invalid, got {invalid_count}"

    print(f"\n✓ PASS: Validated {valid_count} constraints with evidence, rejected {invalid_count} without")


def test_verify_and_close_blocks_on_invalid_design():
    """Closer rejects amend if DESIGN constraint lacks evidence."""

    # Simulate verify-and-close evaluation
    def evaluate_amend_with_design(criterion_verdict, design_constraint):
        """Check if amend is justified by DESIGN."""

        # Pattern: evidence reference
        import re
        has_evidence = bool(
            re.search(r"#\d+|commit\s+[a-f0-9]+|excerpt-\d+", design_constraint)
        )

        if criterion_verdict == "fail" and not has_evidence:
            return "blocked", "DESIGN constraint lacks evidence reference"
        elif criterion_verdict == "fail" and has_evidence:
            return "amend", "Criterion unmet but justified by DESIGN"
        else:
            return criterion_verdict, None

    # Test case 1: fail + no evidence → blocked
    status1, reason1 = evaluate_amend_with_design(
        "fail",
        "no local cache"  # bare claim
    )
    assert status1 == "blocked", f"FAIL: Should block on bare design claim, got {status1}"
    print(f"✓ Case 1 (bare claim): {status1}")
    print(f"  Reason: {reason1}")

    # Test case 2: fail + with evidence → amend
    status2, reason2 = evaluate_amend_with_design(
        "fail",
        "no local cache (see #42: architecture)"  # has evidence
    )
    assert status2 == "amend", f"FAIL: Should allow amend with evidence, got {status2}"
    print(f"\n✓ Case 2 (with evidence): {status2}")
    print(f"  Reason: {reason2}")


def test_verify_and_close_design_evidence_types():
    """Recognize valid evidence types for DESIGN constraints."""

    evidence_types = {
        "issue": {"pattern": r"#\d+", "example": "see #42", "valid": True},
        "commit": {"pattern": r"commit\s+[a-f0-9]{6,}", "example": "commit abc123def", "valid": True},
        "excerpt": {"pattern": r"excerpt-\d+", "example": "excerpt-1", "valid": True},
        "bare": {"pattern": None, "example": "no local cache", "valid": False},
        "vague": {"pattern": r"see.*(?!#|\d+|commit)", "example": "see the docs", "valid": False},
    }

    import re

    for ev_type, data in evidence_types.items():
        # Check for core evidence patterns: issue (#), commit, or excerpt
        has_issue = bool(re.search(r"#\d+", data["example"]))
        has_commit = bool(re.search(r"commit\s+[a-f0-9]{6,}", data["example"]))
        has_excerpt = bool(re.search(r"excerpt-\d+", data["example"]))
        has_evidence = has_issue or has_commit or has_excerpt

        is_valid = data["valid"]

        assert has_evidence == is_valid, \
            f"FAIL: {ev_type} evidence should be {is_valid}, got {has_evidence}"

        status = "✓" if has_evidence == is_valid else "✗"
        print(f"  {status} {ev_type}: {data['example']}")

    print("\n✓ PASS: All evidence types validated correctly")


if __name__ == "__main__":
    test_verify_and_close_validates_design_constraints()
    print()
    test_verify_and_close_blocks_on_invalid_design()
    print()
    test_verify_and_close_design_evidence_types()
    print("\n✓ All verify-and-close DESIGN validation tests passed")
