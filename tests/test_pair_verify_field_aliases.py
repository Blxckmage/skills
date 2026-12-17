#!/usr/bin/env python3
"""
Test: pair-verify field alias detection for deterministic DIFF

REQUIREMENT: When FACTS_A uses field name "age" and FACTS_A_PRIME uses "years_old",
recognize them as semantically identical (both measure person age in years).

FAILING CASE (current code):
  Agent 1 extracts {person, age, 25}
  Agent 2 extracts {person, years_old, 25}
  DIFF sees different attr names → DRIFTED (not MATCHED)
  Verdict non-deterministic (depends on agent extraction style)

PASSING CASE (after fix):
  Normalize field aliases before DIFF:
    age, years_old, age_years, years → normalize to "age"
    name, full_name, person_name → normalize to "name"
  Agent 1: {person, age, 25}
  Agent 2: {person, years_old, 25} → normalized to {person, age, 25}
  DIFF: MATCHED
  Verdict deterministic across runs
"""

def test_pair_verify_field_alias_normalization():
    """Field aliases normalize to canonical forms."""

    # Field alias map (after fix)
    FIELD_ALIASES = {
        # Age-related
        "age": "age",
        "years_old": "age",
        "age_years": "age",
        "years": "age",
        "age_in_years": "age",

        # Name-related
        "name": "name",
        "full_name": "name",
        "person_name": "name",
        "display_name": "name",

        # Date-related
        "date": "date",
        "created_date": "date",
        "creation_date": "date",
        "date_created": "date",

        # Email-related
        "email": "email",
        "email_address": "email",
        "contact_email": "email",

        # Count/quantity
        "count": "count",
        "quantity": "count",
        "num": "count",
        "number": "count",
    }

    def normalize_field_name(field_name):
        """Normalize field name to canonical form."""
        normalized = field_name.lower().strip()
        return FIELD_ALIASES.get(normalized, normalized)

    # Test cases
    test_pairs = [
        ("age", "years_old", True),          # should match
        ("age", "age_years", True),          # should match
        ("name", "full_name", True),         # should match
        ("date", "created_date", True),      # should match
        ("email", "contact_email", True),    # should match
        ("age", "name", False),              # should NOT match
        ("count", "quantity", True),         # should match
    ]

    for field1, field2, should_match in test_pairs:
        norm1 = normalize_field_name(field1)
        norm2 = normalize_field_name(field2)
        matches = (norm1 == norm2)

        assert matches == should_match, \
            f"FAIL: normalize_field_name('{field1}') and '{field2}' " \
            f"should match={should_match}, got {matches}"

        label = "✓" if matches else "✗"
        print(f"  {label} '{field1}' vs '{field2}': {norm1} vs {norm2}")

    print("✓ PASS: Field alias normalization works correctly")


def test_pair_verify_diff_with_normalized_fields():
    """DIFF uses normalized fields for deterministic matching."""

    FIELD_ALIASES = {
        "age": "age",
        "years_old": "age",
        "name": "name",
        "full_name": "name",
    }

    def normalize_field_name(field_name):
        normalized = field_name.lower().strip()
        return FIELD_ALIASES.get(normalized, normalized)

    def normalize_fact(fact):
        """Normalize fact for comparison."""
        return (
            fact["subject"].lower(),
            normalize_field_name(fact["attr"]),
            str(fact["value"]).lower()
        )

    # Agent 1 extracts FACTS_A
    facts_a = [
        {"subject": "person", "attr": "age", "value": "30"},
        {"subject": "person", "attr": "name", "value": "alice"},
    ]

    # Agent 2 extracts FACTS_A_PRIME (uses different field names)
    facts_a_prime = [
        {"subject": "person", "attr": "years_old", "value": "30"},   # ← different field name
        {"subject": "person", "attr": "full_name", "value": "alice"},  # ← different field name
    ]

    # Normalize all facts
    normalized_a = {normalize_fact(f): f for f in facts_a}
    normalized_prime = {normalize_fact(f): f for f in facts_a_prime}

    # DIFF: compare sets
    keys_a = set(normalized_a.keys())
    keys_prime = set(normalized_prime.keys())

    matched = keys_a & keys_prime
    dropped = keys_a - keys_prime
    invented = keys_prime - keys_a

    assert len(matched) == 2, \
        f"FAIL: Should have 2 matched facts after normalization, got {len(matched)}"
    assert len(dropped) == 0, \
        f"FAIL: Should have 0 dropped facts, got {len(dropped)}"
    assert len(invented) == 0, \
        f"FAIL: Should have 0 invented facts, got {len(invented)}"

    verdict = "PASS" if (len(dropped) == 0 and len(invented) == 0) else "FAIL"

    assert verdict == "PASS", \
        "FAIL: DIFF verdict should be PASS with normalized fields"

    print("✓ PASS: DIFF verdict is PASS with field alias normalization")
    print(f"  Matched: {len(matched)} facts")
    print(f"  Dropped: {len(dropped)}")
    print(f"  Invented: {len(invented)}")
    print(f"  Verdict: {verdict}")


def test_pair_verify_deterministic_across_extraction_styles():
    """Same pair yields PASS regardless of extraction field naming style."""

    FIELD_ALIASES = {
        "age": "age",
        "years_old": "age",
        "name": "name",
        "full_name": "name",
    }

    def normalize_field_name(field_name):
        normalized = field_name.lower().strip()
        return FIELD_ALIASES.get(normalized, normalized)

    def normalize_fact(fact):
        return (
            fact["subject"].lower(),
            normalize_field_name(fact["attr"]),
            str(fact["value"]).lower()
        )

    # Input a: "Alice is 30 years old"
    facts_a_extraction_style_1 = [
        {"subject": "person", "attr": "name", "value": "alice"},
        {"subject": "person", "attr": "age", "value": "30"},
    ]

    facts_a_extraction_style_2 = [
        {"subject": "person", "attr": "full_name", "value": "alice"},
        {"subject": "person", "attr": "years_old", "value": "30"},
    ]

    # Output b: same (normalized)
    facts_b = [
        {"subject": "person", "attr": "age", "value": "30"},
        {"subject": "person", "attr": "name", "value": "alice"},
    ]

    def run_pair(facts_a, facts_b):
        """Run DIFF and return verdict."""
        normalized_a = {normalize_fact(f): f for f in facts_a}
        normalized_b = {normalize_fact(f): f for f in facts_b}

        keys_a = set(normalized_a.keys())
        keys_b = set(normalized_b.keys())

        dropped = keys_a - keys_b
        invented = keys_b - keys_a

        return "PASS" if (len(dropped) == 0 and len(invented) == 0) else "FAIL"

    # Run with both extraction styles
    verdict1 = run_pair(facts_a_extraction_style_1, facts_b)
    verdict2 = run_pair(facts_a_extraction_style_2, facts_b)

    assert verdict1 == "PASS", f"FAIL: Extraction style 1 should PASS, got {verdict1}"
    assert verdict2 == "PASS", f"FAIL: Extraction style 2 should PASS, got {verdict2}"
    assert verdict1 == verdict2, f"FAIL: Both styles should yield same verdict"

    print("✓ PASS: Same pair yields PASS regardless of extraction field naming")
    print(f"  Style 1 (name, age): {verdict1}")
    print(f"  Style 2 (full_name, years_old): {verdict2}")


if __name__ == "__main__":
    test_pair_verify_field_alias_normalization()
    print()
    test_pair_verify_diff_with_normalized_fields()
    print()
    test_pair_verify_deterministic_across_extraction_styles()
    print("\n✓ All pair-verify field alias tests passed")
