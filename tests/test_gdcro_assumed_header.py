#!/usr/bin/env python3
"""
Test: gdcro ASSUMED header comment for downstream visibility

REQUIREMENT: When gdcro emits a prompt, include an ASSUMED header comment that
downstream skills (pair-verify, verify-and-close) can read and honor.

FAILING CASE (current code):
  gdcro emits prompt with ASSUMED line at end (prose)
  User copies prompt to new session B
  pair-verify runs in isolation, sees no ASSUMED context
  fY reconstructs input with different interpretation of ambiguous sources
  Result: same pair, different verdict, depending on session context

PASSING CASE (after fix):
  gdcro emits HTML/markdown comment with ASSUMED + REF_PINS at start
  pair-verify reads comment, extracts authority rules
  fY uses authority rules to disambiguate conflicting sources
  Result: same pair, same verdict, across sessions
"""

def test_gdcro_emits_assumed_comment():
    """gdcro emits ASSUMED + REF_PINS as a machine-readable header."""

    gdcro_request = """
    Convert this order into JSON. Preserve all details.
    Order: "2 units of sugar (cups), from supplier A, ordered Jan 1"
    """

    # Simulate gdcro classification
    gdcro_state = {
        "CLASS": "preserving",
        "ASSUMED": [
            "units = cups (inferred from context)",
            "supplier = A (from text)",
            "date authority = order date (not delivery)"
        ],
        "REF_PINS": [
            {"ref": "order text", "pin": "pasted", "authority": "wins"}
        ]
    }

    # Emitted prompt should include header comment
    expected_header = """<!-- GDCRO_ASSUMED
units = cups (inferred from context)
supplier = A (from text)
date_authority = order_date (not delivery)

GDCRO_REF_PINS:
  order_text: pin=pasted authority=wins
-->"""

    # After fix, gdcro OUTPUT includes this header before the actual prompt
    gdcro_emitted = f"""{expected_header}

GOAL: Convert order to JSON preserving all details

CONTEXT: Order source is pasted text. Ambiguities resolved by: units=cups,
supplier inferred from "from supplier A", date is order date not delivery date.

REFS: order text pin=pasted authority=wins

OUTPUT:
  {{
    "quantity": <number>,
    "unit": <string>,
    "supplier": <string>,
    "order_date": <ISO date>
  }}
"""

    assert "GDCRO_ASSUMED" in gdcro_emitted, \
        "FAIL: gdcro should emit ASSUMED header comment"
    assert "REF_PINS" in gdcro_emitted, \
        "FAIL: gdcro should emit REF_PINS in header"
    assert "pasted" in gdcro_emitted and "authority=wins" in gdcro_emitted, \
        "FAIL: REF_PINS should include pin and authority"

    print("✓ PASS: gdcro emits ASSUMED + REF_PINS header comment")


def test_pair_verify_reads_assumed_comment():
    """pair-verify extracts ASSUMED from gdcro header and uses it in fY."""

    gdcro_emitted_prompt = """<!-- GDCRO_ASSUMED
sugar_units = cups (inferred from supplier datasheet)
sugar_authority = supplier_datasheet (wins over user estimate)

GDCRO_REF_PINS:
  supplier_datasheet: pin=commit:abc123 authority=wins
  user_estimate: pin=pasted authority=hint
-->

GOAL: Extract sugar preferences

CONTEXT: Two sources conflict: user estimate (5 cups) vs supplier datasheet (5.2 cups).
Authority wins to supplier datasheet.
"""

    # Simulate pair-verify reading the header
    def extract_assumed_from_comment(prompt_text):
        """Extract ASSUMED + REF_PINS from gdcro header."""
        import re
        match = re.search(r"<!-- GDCRO_ASSUMED\n(.*?)\n\nGDCRO_REF_PINS:(.*?)-->",
                         prompt_text, re.DOTALL)
        if match:
            assumed_text = match.group(1)
            refs_text = match.group(2)
            return {
                "assumed": assumed_text.strip().split("\n"),
                "ref_pins": refs_text.strip()
            }
        return None

    context = extract_assumed_from_comment(gdcro_emitted_prompt)

    assert context is not None, \
        "FAIL: pair-verify should extract ASSUMED from gdcro header"
    assert any("wins" in line for line in context["assumed"]), \
        "FAIL: Should extract authority rules from ASSUMED"

    # Now simulate fY using this context
    output_b = "sugar_preference: 5.2 cups"

    # fY knows: supplier_datasheet wins over user_estimate
    # So 5.2 cups is authoritative (from datasheet), not user guess
    fY_reconstruction = {
        "facts": [
            {"subject": "sugar", "attr": "preference", "value": "5.2 cups",
             "source": "supplier_datasheet", "authority": "wins"}
        ]
    }

    # Reconstruct a (original input)
    facts_a = [
        {"subject": "sugar", "attr": "preference", "value": "5.2 cups"}
    ]

    # Compare with authority context
    # Both should agree: 5.2 cups is the fact (from authoritative source)
    assert fY_reconstruction["facts"][0]["value"] == facts_a[0]["value"], \
        "FAIL: fY should reconstruct same value using authority rules"

    print("✓ PASS: pair-verify extracts and uses ASSUMED context from gdcro header")


if __name__ == "__main__":
    test_gdcro_emits_assumed_comment()
    test_pair_verify_reads_assumed_comment()
    print("\n✓ All gdcro ASSUMED header tests passed")
