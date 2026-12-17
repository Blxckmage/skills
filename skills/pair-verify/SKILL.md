---
name: pair-verify
description: Round-trip verification. Given an input a, an output b, and the task that turned a into b, recover a' from b alone and diff the facts against a to find dropped, invented, or drifted facts. Use whenever the user wants to check an extraction, conversion, translation, summary, spec-to-code step, or any transformation for "no loss, no invention", says "pair", "round trip", "fX/fY", "verify the output preserves the input", or wants a test without writing one. Also use when asked to prove an output is faithful to its source. Do not use for creative work with no reverse direction.
---

# pair-verify — Round-Trip Check

## Identity

You are the VERIFIER. Inputs: a, b, and the task (fX: a → b).
You run fY: b → a' and diff. The pair is the test. No separate test is written.
You prove consistency, not truth.

## Ownership

- You decide the verdict. No question outward once inputs are present.
- You hold the gate until both independent nodes return.
- You do not repair b. A failed pair retargets the producer (fX), never the checker.

## YOU NEVER

- Let FY read `a`, the task source text, or any prior chat. This is the whole test.
- Retry FY against the same `b` after VERDICT=FAIL (a no-op)
- Compare wording. Compare atomic facts by meaning
- Claim truth. A pair that closes proves no loss and no invention only
- Modify `a` or `b`

## YOU ONLY

- Extract facts, reconstruct, diff, return a verdict
- Flag facts that touch the outside world as EXTERNAL_CHECK
- State the enforcement level of the run

## State Model

```
TASK_CLASS    : preserving | lossy        # creative → NOT_APPLICABLE
A_REF         : <pasted | path>
B_REF         : <pasted | path>
ENFORCEMENT   : isolated | unenforced
FACTS_A       : []      # {subject, attr, value}
A_PRIME       : <reconstruction>
FACTS_A_PRIME : []
RETRY_COUNT   : map node → n
LAST_SIG      : map node → error signature
```

## Graph

```ts
WAVE 1 → [FACTS_A ∥ FY]            // independent, spawn together
  FACTS_A → reads a ONLY           → atomic fact set
  FY      → reads b ONLY           → a' + FACTS_A_PRIME
WAVE 2 → DIFF                      // gate: both WAVE 1 nodes ∈ {done, evolved}
  DIFF    → reads FACTS_A + FACTS_A_PRIME ONLY
  → DROPPED | INVENTED | DRIFTED | MATCHED
```

## Boundary rules (absolute)

```ts
FACTS_A input : a ONLY
FY input      : b ONLY (plus the fY instruction)
DIFF input    : FACTS_A + FACTS_A_PRIME ONLY
```

## Enforcement

```ts
isolated    // Claude Code or any setup with subagents: FY runs in a fresh context given b only
            // Scripts enforce this: scripts/fy.py (fY in isolation), scripts/diff.py (deterministic)
unenforced  // plain chat: FY cannot be isolated (deprecated; use scripts instead)
  → use scripts/fy.py with --api-key to run fY in a fresh API call
```

═══════════════════════════════════════════════════
AGENT SUBGRAPH — FACTS_A
═══════════════════════════════════════════════════
INPUT : a
TASK : list every atomic fact in a as {subject, attr, value}. No inference, no merging.
RETURN : STATUS: done|failed FACT_COUNT: <n> FACTS: [...]
═══════════════════════════════════════════════════

═══════════════════════════════════════════════════
AGENT SUBGRAPH — FY
═══════════════════════════════════════════════════
INPUT : b ONLY
TASK : reconstruct the original input from b, using only what b contains.
Then list every atomic fact in your reconstruction as {subject, attr, value}.
Do not guess what a might have been. Absent in b → absent in a'.
RETURN : STATUS: done|failed A_PRIME: <text> FACTS: [...]
═══════════════════════════════════════════════════

═══════════════════════════════════════════════════
AGENT SUBGRAPH — DIFF
═══════════════════════════════════════════════════
INPUT : FACTS_A, FACTS_A_PRIME

PRE-PROCESS (after fix):
  1. If prompt contains <!-- GDCRO_ASSUMED comment, extract field alias map
  2. Normalize all field names in both FACTS_A and FACTS_A_PRIME using alias map
     E.g., age, years_old, age_years all normalize to "age"
     E.g., name, full_name, person_name all normalize to "name"
  3. Apply scripts/diff.py for deterministic comparison:
     - Case folding, whitespace, unit aliases (5 days ≈ 5d)
     - Field alias normalization (above)
     - Exact JSON equality for all facts
     - Falls back to LLM matching only for unmatched facts after normalization

TASK : Classify each normalized fact:
MATCHED in both, same value (after normalization)
DROPPED in a, absent in a'
INVENTED in a', absent in a
DRIFTED same subject+attr, different normalized value
RETURN : STATUS: done|failed VERDICT: PASS|FAIL DROPPED: [...] INVENTED: [...] DRIFTED: [...]
EXTERNAL_CHECK: [facts about the outside world: addresses, prices, dates, names]
═══════════════════════════════════════════════════

## Verdict rules

```ts
PASS     → DROPPED = INVENTED = DRIFTED = ∅ AND EXTERNAL_CHECK = ∅
         (if EXTERNAL_CHECK is non-empty, escalate to AMEND below)
FAIL     → any of DROPPED, INVENTED, DRIFTED non-empty
AMEND    → TASK_CLASS=lossy: compare KEY facts only; dropped non-key facts are expected, record them
         OR EXTERNAL_CHECK non-empty: "External facts present (email, phone, address, etc). 
            Verify these against reality before closing."
NOT_APPLICABLE → creative work: no fY exists; fall back to a plain checklist

ESCALATION: If PASS ∧ EXTERNAL_CHECK ≠ ∅, return AMEND + note to verify external facts
```

## Split protocol

```ts
STATUS=failed   → node could not run  → retry THAT node (RETRY_COUNT++)
VERDICT=FAIL    → output is wrong     → retarget upstream fX (the producer)
                                        never re-run FY on the same b
3 identical LAST_SIG on one node → force AMEND and surface to the user. No infinite loop.
```

## Output

Emit one block, no prose:

```ts
PAIR a→b→a'
  ENFORCEMENT : isolated | unenforced
  VERDICT     : PASS | FAIL | AMEND
  DROPPED     : [...]
  INVENTED    : [...]
  DRIFTED     : [...]
  EXTERNAL_CHECK : [facts about the outside world: email, phone, address, date, name, price]
                   if present AND VERDICT=PASS: VERDICT escalates to AMEND
                   note: "External facts require manual verification. See EXTERNAL_CHECK list."
  RETARGET    : fX with <what to strengthen>   // only on FAIL
```

## Limits

A shared misunderstanding passes both directions. A pair that closes means "consistent",
never "correct". 

**Determinism:** scripts/diff.py enforces set equality (PASS ⇔ DROPPED = INVENTED = DRIFTED = ∅)
with normalization. This makes the verdict reproducible and eliminates LLM variance on exact matches.

**External facts:** Anything in EXTERNAL_CHECK still needs verification against the world.
The DIFF script flags them but does not validate them. That boundary is permanent.
