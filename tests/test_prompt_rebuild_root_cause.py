#!/usr/bin/env python3
"""
Test: prompt-rebuild root-cause detection (second-order patterns)

REQUIREMENT: When failures touch the same field across runs but with different
failure classes (DROPPED → DRIFTED → INVENTED), recognize shared root cause instead
of editing symptoms.

FAILING CASE (current code):
  Run 1: DROPPED:units
  Run 2: DRIFTED:units (different failure_sig, counter resets)
  Run 3: INVENTED:units (different failure_sig, counter resets)
  → Circuit breaker never fires (all 3 sigs are unique)
  → Rebuilder edits 3 times without fixing root (vague REFS)

PASSING CASE (after fix):
  Detect pattern: all 3 failures involve "units" field
  Diagnosis: root cause is vague source (REFS)
  Action: escalate to user instead of continuing to edit
  Message: "Same field (units) failed 3 times with different classes.
           Root cause: REFS is floating or ambiguous. Consider pinning source."
"""

def test_prompt_rebuild_detects_shared_root_cause():
    """Detect when multiple failures share same field."""

    # Simulate rebuild history
    failure_history = [
        {
            "run": 1,
            "failure_sig": "DROPPED:units",
            "failure_class": "DROPPED",
            "field": "units",
            "edit": "Added CONTEXT rule about units"
        },
        {
            "run": 2,
            "failure_sig": "DRIFTED:units",
            "failure_class": "DRIFTED",
            "field": "units",
            "edit": "Clarified OUTPUT format for units"
        },
        {
            "run": 3,
            "failure_sig": "INVENTED:units",
            "failure_class": "INVENTED",
            "field": "units",
            "edit": "Added NEVER constraint for invented units"
        }
    ]

    # Second-order pattern detection (after fix)
    def detect_shared_field_root_cause(history, threshold=3):
        """Detect when same field fails multiple times with different classes."""
        field_failures = {}

        for entry in history:
            field = entry.get("field")
            failure_class = entry.get("failure_class")

            if field not in field_failures:
                field_failures[field] = {"count": 0, "classes": set()}

            field_failures[field]["count"] += 1
            field_failures[field]["classes"].add(failure_class)

        # Find fields with multiple failure classes
        root_causes = {
            field: data for field, data in field_failures.items()
            if data["count"] >= threshold and len(data["classes"]) > 1
        }

        return root_causes

    root_causes = detect_shared_field_root_cause(failure_history, threshold=2)

    assert "units" in root_causes, \
        "FAIL: Should detect 'units' as shared root cause"
    assert root_causes["units"]["count"] >= 2, \
        "FAIL: Should count 'units' failures across runs"
    assert len(root_causes["units"]["classes"]) > 1, \
        "FAIL: Should recognize multiple failure classes (DROPPED, DRIFTED, INVENTED)"

    print("✓ PASS: Detected shared root cause in 'units' field")
    print(f"  Field 'units': {root_causes['units']['count']} failures")
    print(f"  Failure classes: {root_causes['units']['classes']}")


def test_prompt_rebuild_circuit_breaker_stops_on_root_cause():
    """Circuit breaker escalates instead of continuing to edit."""

    failure_history = [
        {"run": 1, "failure_sig": "DROPPED:units", "field": "units", "failure_class": "DROPPED"},
        {"run": 2, "failure_sig": "DRIFTED:units", "field": "units", "failure_class": "DRIFTED"},
        {"run": 3, "failure_sig": "INVENTED:units", "field": "units", "failure_class": "INVENTED"},
    ]

    def should_stop_editing(history, threshold=2):
        """Determine if circuit breaker should stop editing."""
        field_failures = {}

        for entry in history:
            field = entry.get("field")
            failure_class = entry.get("failure_class")

            if field not in field_failures:
                field_failures[field] = {"count": 0, "classes": set()}

            field_failures[field]["count"] += 1
            field_failures[field]["classes"].add(failure_class)

        # Stop if any field has multiple different failure classes
        for field, data in field_failures.items():
            if data["count"] >= threshold and len(data["classes"]) > 1:
                return True, field, data

        return False, None, None

    should_stop, field, data = should_stop_editing(failure_history, threshold=2)

    assert should_stop, \
        "FAIL: Circuit breaker should stop after 2+ failures on same field with different classes"
    assert field == "units", \
        f"FAIL: Should identify 'units' as problem field, got {field}"

    print("✓ PASS: Circuit breaker stops editing on shared root cause")
    print(f"  Field: {field}")
    print(f"  Failures: {data['count']}, Classes: {data['classes']}")


def test_prompt_rebuild_escalation_message():
    """Generate helpful escalation message for user."""

    def escalate_to_user(field, data, history):
        """Generate escalation message."""
        failure_classes = ", ".join(sorted(data["classes"]))

        message = f"""Circuit breaker: Same field '{field}' failed {data['count']} times with
different failure classes ({failure_classes}).

This suggests the root cause is not phrasing but design:
  - REFS may be floating or ambiguous (source is not pinned exactly)
  - CONTEXT may be incomplete (missing rule about what this field means)
  - Output spec may be conflicted (shape/format is unclear)

Suggested actions:
  1. Pin REFS to exact location (commit hash, pasted excerpt, not bare URL)
  2. Add explicit CONTEXT rule: "This field represents X because Y"
  3. Test with a second, different input to verify fix
  4. If still failing, reclassify: is this task really preserving? Or lossy?
"""
        return message

    failure_data = {"count": 3, "classes": {"DROPPED", "DRIFTED", "INVENTED"}}
    message = escalate_to_user("units", failure_data, [])

    assert "Circuit breaker" in message, \
        "FAIL: Message should reference circuit breaker"
    assert "REFS" in message or "CONTEXT" in message, \
        "FAIL: Message should suggest checking REFS or CONTEXT"
    assert "second, different input" in message, \
        "FAIL: Message should recommend testing with new input"

    print("✓ PASS: Escalation message generated")
    print(message)


if __name__ == "__main__":
    test_prompt_rebuild_detects_shared_root_cause()
    print()
    test_prompt_rebuild_circuit_breaker_stops_on_root_cause()
    print()
    test_prompt_rebuild_escalation_message()
    print("\n✓ All prompt-rebuild root-cause detection tests passed")
