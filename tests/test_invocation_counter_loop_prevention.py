#!/usr/bin/env python3
"""
Test: Infinite loop prevention - invocation counter

REQUIREMENT: If a prompt goes through gdcro → verify-and-close → pair-verify →
prompt-rebuild cycle more than 3 times without converging, escalate to user instead
of continuing to loop.

FAILING CASE (current code):
  gdcro runs, emits prompt
  User runs verify-and-close → pair-verify fails → prompt-rebuild fires
  User runs gdcro again on rebuilt prompt
  → Loop continues indefinitely, each cycle doing marginal edits

PASSING CASE (after fix):
  Track invocation count per prompt (by content hash or explicit counter)
  If count >= 3, escalate instead of continuing
  Message: "Prompt has been rebuilt 3+ times. Root issue is likely design,
           not phrasing. Consider: reclassify task, pin sources, simplify scope."
"""

def test_invocation_counter_tracks_reruns():
    """Track how many times a prompt has been through the cycle."""

    import hashlib

    # Simulate prompt edits across runs
    prompts = [
        "GOAL: Extract sugar preferences\nCONTEXT: From user input",
        "GOAL: Extract sugar preferences\nCONTEXT: From user input, infer units",
        "GOAL: Extract sugar preferences\nCONTEXT: From user input, infer units, normalize",
        "GOAL: Extract sugar preferences\nCONTEXT: From user input, infer units, normalize, validate",
    ]

    def get_prompt_identity(prompt):
        """Hash prompt to track reruns."""
        return hashlib.sha256(prompt.encode()).hexdigest()[:8]

    def track_invocation(prompt, invocation_map):
        """Track how many times this prompt has been invoked."""
        prompt_id = get_prompt_identity(prompt)

        if prompt_id not in invocation_map:
            invocation_map[prompt_id] = 0

        invocation_map[prompt_id] += 1
        return invocation_map[prompt_id]

    invocation_map = {}

    for i, prompt in enumerate(prompts, 1):
        count = track_invocation(prompt, invocation_map)
        print(f"  Run {i}: invocation count = {count}")

    # Each prompt is different, so each should have count=1
    for prompt_id, count in invocation_map.items():
        assert count == 1, f"FAIL: Each unique prompt should have count=1, got {count}"

    print("✓ PASS: Tracked invocation count per unique prompt")


def test_invocation_counter_detects_reruns():
    """Detect when user re-invokes same prompt without substantial changes."""

    import hashlib

    def get_prompt_identity(prompt):
        """Hash prompt to detect reruns."""
        return hashlib.sha256(prompt.encode()).hexdigest()[:8]

    def should_escalate(prompt, invocation_map, threshold=3):
        """Check if prompt has exceeded invocation threshold."""
        prompt_id = get_prompt_identity(prompt)

        if prompt_id not in invocation_map:
            invocation_map[prompt_id] = 0

        invocation_map[prompt_id] += 1
        count = invocation_map[prompt_id]

        return count >= threshold, count

    invocation_map = {}

    # Same prompt, run 4 times
    prompt = "GOAL: Extract sugar\nCONTEXT: From input"

    for run in range(1, 5):
        should_escalate_flag, count = should_escalate(prompt, invocation_map, threshold=3)

        if run < 3:
            assert not should_escalate_flag, \
                f"FAIL: Run {run} should not escalate yet"
            print(f"  Run {run}: count={count}, escalate=False ✓")
        else:
            assert should_escalate_flag, \
                f"FAIL: Run {run} should escalate (count={count} >= 3)"
            print(f"  Run {run}: count={count}, escalate=True ✓")

    print("\n✓ PASS: Detected reruns and escalated at threshold")


def test_escalation_message_for_infinite_loop():
    """Generate helpful escalation message when loop is detected."""

    def generate_escalation_message(invocation_count):
        """Create message for user when loop detected."""
        message = f"""Circuit breaker: Prompt has been through rebuild cycle {invocation_count} times.

This suggests the root issue is not prompt phrasing but task design.

Possible root causes:
  1. Task is fundamentally lossy (not preserving). Reclassify as lossy or creative.
  2. Sources are floating/ambiguous. Pin REFS to exact commits, not bare URLs.
  3. Criteria are vague. Tighten GOAL and DONE WHEN to be checkable.
  4. Scope is too broad. Split into smaller, single-purpose prompts.

Recommended action:
  Stop editing this prompt. Instead:
  - Review the original request
  - Clarify what "done" actually means (testable criterion?)
  - If testing is impossible, the task is creative/lossy, not preserving
  - Rewrite from scratch with clearer scope

Current prompt may be unsalvageable without design change.
"""
        return message

    message = generate_escalation_message(4)

    assert "Circuit breaker" in message, \
        "FAIL: Message should reference circuit breaker"
    assert "reclassify" in message.lower(), \
        "FAIL: Message should suggest reclassification"
    assert "Pin REFS" in message, \
        "FAIL: Message should suggest pinning sources"

    print("✓ PASS: Escalation message generated")
    print(message)


def test_invocation_counter_resets_on_different_prompt():
    """Counter resets when prompt substantially changes."""

    import hashlib

    def get_prompt_identity(prompt):
        return hashlib.sha256(prompt.encode()).hexdigest()[:8]

    def track_invocation(prompt, invocation_map):
        prompt_id = get_prompt_identity(prompt)

        if prompt_id not in invocation_map:
            invocation_map[prompt_id] = 0

        invocation_map[prompt_id] += 1
        return invocation_map[prompt_id], prompt_id

    invocation_map = {}

    # Prompt A, run 3 times
    prompt_a = "GOAL: Extract A\nCONTEXT: From A"
    for run in range(3):
        count, pid = track_invocation(prompt_a, invocation_map)
        assert count <= 3, f"FAIL: Prompt A count should be <= 3, got {count}"

    # Prompt B (different), run once
    prompt_b = "GOAL: Extract B\nCONTEXT: From B"
    count_b, pid_b = track_invocation(prompt_b, invocation_map)

    # Should be 1 (new prompt)
    assert count_b == 1, \
        f"FAIL: Prompt B (new) should have count=1, got {count_b}"

    # Different PIDs
    assert pid != pid_b, \
        "FAIL: Different prompts should have different IDs"

    print("✓ PASS: Counter resets for different prompts")
    print(f"  Prompt A (3 runs): {len([k for k, v in invocation_map.items() if v == 3])} prompt(s) with count 3")
    print(f"  Prompt B (1 run): {len([k for k, v in invocation_map.items() if v == 1])} prompt(s) with count 1")


if __name__ == "__main__":
    test_invocation_counter_tracks_reruns()
    print()
    test_invocation_counter_detects_reruns()
    print()
    test_escalation_message_for_infinite_loop()
    print()
    test_invocation_counter_resets_on_different_prompt()
    print("\n✓ All invocation counter tests passed")
