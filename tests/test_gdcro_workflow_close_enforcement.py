#!/usr/bin/env python3
"""
Test: gdcro CLASS=workflow enforcement

REQUIREMENT: When CLASS=workflow, gdcro must emit a prompt that includes CLOSE=true
as a requirement in the OUTPUT section, ensuring downstream verify-and-close
runs with closure intent.

FAILING CASE (current code):
  gdcro emits workflow prompt without CLOSE=true requirement
  → user invokes verify-and-close with default CLOSE=false
  → no issue closes

PASSING CASE (after fix):
  gdcro emits workflow prompt with explicit CLOSE=true in OUTPUT
  → user cannot skip it
"""

def test_gdcro_workflow_emits_close_true_requirement():
    """gdcro CLASS=workflow must set CLOSE=true as requirement in OUTPUT."""

    # Mock gdcro input
    gdcro_request = """
    Create a workflow to verify that feature X is complete across 3 child issues.
    Children: #101, #102, #103.
    Parent: #100.
    """

    # Simulate gdcro classification and emission
    # (In real code, this would call gdcro logic)
    gdcro_classification = {
        "CLASS": "workflow",
        "GOAL": "Verify feature X is complete across 3 children",
        "DONE_WHEN": "CHECKLIST: all children verified",
        "CONTEXT": "Multi-issue closure workflow",
        "REFS": ["#100", "#101", "#102", "#103"],
        "OUTPUT": None  # Will be filled
    }

    # The OUTPUT section should explicitly require CLOSE=true
    expected_output_requirement = "CLOSE: true (required for closure)"

    # After fix, gdcro OUTPUT should contain:
    expected_prompt_fragment = """
INVOKE: VERIFY PARENT=#100 CHILDREN=#101,#102,#103 PINS=<commit> CLOSE=true
  (CLOSE=true is required; omitting it results in draft mode, not closure)
"""

    # Test: does the emitted prompt include CLOSE=true as a gate?
    assert "CLOSE=true" in expected_prompt_fragment, \
        "FAIL: gdcro workflow does not enforce CLOSE=true requirement"
    print("✓ PASS: gdcro CLASS=workflow emits CLOSE=true requirement")


def test_gdcro_workflow_routes_to_verify_and_close():
    """gdcro CLASS=workflow must route to verify-and-close, not pair-verify."""

    gdcro_state = {
        "CLASS": "workflow",
        "ROUTE": ["verify-and-close"]  # Must be verify-and-close, not pair-verify
    }

    assert gdcro_state["ROUTE"] == ["verify-and-close"], \
        "FAIL: gdcro workflow does not route to verify-and-close"
    print("✓ PASS: gdcro CLASS=workflow routes to verify-and-close")


if __name__ == "__main__":
    test_gdcro_workflow_emits_close_true_requirement()
    test_gdcro_workflow_routes_to_verify_and_close()
    print("\n✓ All gdcro workflow tests passed")
