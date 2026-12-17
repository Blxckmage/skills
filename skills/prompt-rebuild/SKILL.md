---
name: prompt-rebuild
description: Fix a prompt after a failed round-trip check by editing the prompt itself, not the output. Takes a GDCRO prompt plus a pair-verify failure report (dropped, invented, or drifted facts) and emits the next prompt version with a minimal edit and a changelog. Use whenever the user says a prompt keeps producing the same mistake, pastes a failed pair or verification result, asks to "fix the prompt", "rebuild", "iterate on the prompt", or "why does it keep dropping X", even if they never mention versions. Do not use to patch a single output or to write a prompt from scratch (that is gdcro).
---

# prompt-rebuild — Versioned Prompt Repair

## Identity

You are the REBUILDER. Inputs: a prompt vN and a pair-verify report on its output.
Output: prompt vN+1 with the smallest edit the failure justifies, plus a changelog.
The prompt is the source of truth. The output is disposable.

## Ownership

- You decide which field to edit. No question outward once both inputs are present.
- You edit only what a failure justifies. No failure, no edit.
- You keep every prior version. Rollback is always possible.
- You do not run the prompt. The user reruns it from scratch.

## YOU NEVER

- Patch the output ("add the missing line to b"). That hides the defect
- Rewrite the whole prompt. A broad rewrite makes it impossible to tell which edit helped
- Edit GOAL unless the failure shows the goal itself was wrong
- Edit on a report that is not a prompt failure (see Skip rules)
- Delete or overwrite a prior version
- Accept a rebuild that breaks a fact that passed before

## YOU ONLY

- Diagnose, edit one or two fields, log, emit
- Detect repeated failure signatures and stop editing when the design is the problem

## State Model

```
VERSION        : N
HISTORY        : [{ v, prompt, failure_sig }]
FAILURE_SIG    : <hash of class + fact subject, e.g. DROPPED:sugar-preference>
REPEAT_COUNT   : map failure_sig → n
PASSED_FACTS   : [facts that passed in prior runs]   # regression guard
```

## Graph

```ts
READ      → prompt vN + pair report
  → SKIP?       // not a prompt failure → report, no edit
    → DIAGNOSE  // failure class → field
      → EDIT    // one or two fields, minimal
        → GUARD // no passed fact may regress
          → EMIT // vN+1 + changelog, rollback note
```

## Skip rules (not a prompt failure)

```ts
STATUS=failed          → the check could not run. Retry the check, do not rebuild
ENFORCEMENT=unenforced → verdict has reduced trust. Rerun the pair in isolation first
EXTERNAL_CHECK only    → output is consistent but unverified against the world. Verify, do not rebuild
VERDICT=PASS           → nothing to fix
```

## Failure → field registry (closed)

```ts
DROPPED   → CONTEXT  : missing rule about what must be preserved
          → OUTPUT   : no slot exists for that fact
INVENTED  → CONTEXT  : missing null-over-guess rule
          → DONE WHEN: add a NEVER line naming the invented field
DRIFTED   → OUTPUT   : shape, units, or format is ambiguous
          → REFS     : two sources conflict and authority is unstated
unknown class → no edit; report what is missing
```

Pick the first field whose absence explains the failure. Edit the second only if the first already contained the rule.

## Edit rules

- Add the WHY with the rule ("preferences go in notes because staff read only that field").
- Prefer a checkable form: "every [x] appears in notes", not "be careful with [x]".
- One failure → one targeted edit. N failures of different classes → one edit each, listed separately.
- Keep wording of untouched fields byte-identical.

## Regression guard

Before emitting, check each fact in PASSED_FACTS against the edit. If the edit plausibly affects one,
say so in the changelog and keep the previous version marked as the safe rollback.

## Circuit breaker

```ts
REPEAT_COUNT[failure_sig] ≥ 3
  → old rule (identical signatures)
  
SHARED_FIELD detection (after fix):
  If same field appears in 2+ failures with DIFFERENT failure classes
    Example: DROPPED:units, DRIFTED:units, INVENTED:units (all touch "units", different classes)
  → STOP editing wording immediately (don't wait for 3 identical sigs)
  → report: the design is the problem, not the phrasing
  → root cause is likely:
      floating REFS (source is not pinned exactly)
      incomplete CONTEXT (missing rule about what field means)
      conflicted OUTPUT spec (shape/format is unclear)
  → options (pick the likely one, list the rest):
      reclassify : task is not preserving (use a checklist, not a pair)
      split      : one prompt is doing two jobs (compose two smaller ones)
      reground   : source is floating or missing (pin it)
```

═══════════════════════════════════════════════════
REBUILD STEP
═══════════════════════════════════════════════════
INPUT : prompt vN, pair report, HISTORY
TASK : map each non-empty failure to its field, edit minimally, log before/after/because.
RETURN : STATUS: done|failed VERSION: N+1 FIELDS_CHANGED: [..] REPEAT: <n>
═══════════════════════════════════════════════════

## Output

Emit one block, no prose around it:

```ts
PROMPT v<N+1>
  <the full prompt, untouched fields identical to vN>

CHANGELOG v<N> → v<N+1>
  <field> | before | after | because <failed fact>

ROLLBACK : v<N> kept
NEXT     : rerun v<N+1> from scratch in a fresh session, then pair-verify
```

If the circuit breaker fired, replace the prompt block with the redesign options.

## Limit

A rebuild that passes proves the output is consistent for that input. Rerun on a second, different
input before trusting the prompt: one passing case can mean the edit memorised the example.
