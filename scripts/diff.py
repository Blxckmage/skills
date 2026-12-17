#!/usr/bin/env python3
"""
Deterministic DIFF node for pair-verify.
Compares FACTS_A and FACTS_A_PRIME with normalization.
Falls back to LLM matching only when exact comparison fails.

Normalizations:
  - Case folding (lowercase for text values)
  - Whitespace trim
  - Unit standardization (days → days, seconds → seconds, etc.)
  - JSON serialization (consistent ordering)

Usage:
  python3 scripts/diff.py --facts-a <json> --facts-prime <json> [--model <model_id>]

Output (JSON):
  {
    "status": "done" | "failed",
    "verdict": "PASS" | "FAIL" | "AMEND",
    "matched": [...],
    "dropped": [...],
    "invented": [...],
    "drifted": [...],
    "external_check": [...],
    "enforcement": "isolated"
  }
"""

import json
import sys
import argparse
import re
import os
from typing import List, Dict, Any, Tuple, Set
from anthropic import Anthropic

class FactNormalizer:
    """Normalize atomic facts for deterministic comparison."""

    # Unit mappings
    UNIT_ALIASES = {
        "day": "days", "d": "days", "daily": "days",
        "second": "seconds", "sec": "seconds", "s": "seconds",
        "minute": "minutes", "min": "minutes", "m": "minutes",
        "hour": "hours", "hr": "hours", "h": "hours",
        "week": "weeks", "wk": "weeks", "w": "weeks",
        "month": "months", "mo": "months",
        "year": "years", "yr": "years", "y": "years",
        "gram": "grams", "g": "grams",
        "kilogram": "kilograms", "kg": "kilograms",
        "pound": "pounds", "lb": "pounds", "lbs": "pounds",
        "meter": "meters", "m": "meters",
        "kilometer": "kilometers", "km": "kilometers",
        "mile": "miles", "mi": "miles",
    }

    # Field alias mappings (normalize extraction style differences)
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

    # Externality markers (facts about the outside world)
    EXTERNAL_PATTERNS = [
        r"email|@",
        r"phone|tel|mobile",
        r"address|street|city|state|zip|postal",
        r"url|http|domain|link",
        r"date|time|when|timestamp",
        r"name|person|user|contact",
        r"price|cost|money|\$|£|€",
    ]

    @staticmethod
    def is_external(subject: str, attr: str, value: str) -> bool:
        """Check if a fact is about the outside world."""
        combined = f"{subject}|{attr}|{value}".lower()
        return any(re.search(pattern, combined) for pattern in FactNormalizer.EXTERNAL_PATTERNS)

    @staticmethod
    def normalize_field(field_name: str) -> str:
        """Normalize field name to canonical form."""
        normalized = field_name.lower().strip()
        return FactNormalizer.FIELD_ALIASES.get(normalized, normalized)

    @staticmethod
    def normalize_value(value: Any) -> str:
        """Normalize a value for comparison."""
        if isinstance(value, bool):
            return str(value).lower()

        s = str(value).strip().lower()

        # Normalize units: "5 days" → "5|days"
        unit_match = re.match(r"^([\d.]+)\s*(\w+)$", s)
        if unit_match:
            number, unit = unit_match.groups()
            normalized_unit = FactNormalizer.UNIT_ALIASES.get(unit, unit)
            return f"{number}|{normalized_unit}"

        # Remove extra whitespace
        s = re.sub(r"\s+", " ", s)

        return s

    @staticmethod
    def normalize_fact(fact: Dict[str, str]) -> Tuple[str, str, str]:
        """Return (subject, attr, value) normalized for comparison."""
        subject = fact.get("subject", "").strip().lower()
        attr = FactNormalizer.normalize_field(fact.get("attr", ""))
        value = FactNormalizer.normalize_value(fact.get("value", ""))
        return (subject, attr, value)

def diff_facts(facts_a: List[Dict], facts_prime: List[Dict], model: str = None) -> dict:
    """Compare facts with normalization. Fall back to LLM if needed."""

    # Normalize all facts
    normalized_a = {FactNormalizer.normalize_fact(f): f for f in facts_a}
    normalized_prime = {FactNormalizer.normalize_fact(f): f for f in facts_prime}

    keys_a = set(normalized_a.keys())
    keys_prime = set(normalized_prime.keys())

    matched = []
    dropped = []
    invented = []
    drifted = []
    external_check = []

    # Exact matches
    for key in keys_a & keys_prime:
        matched.append(normalized_a[key])

    # Dropped facts
    for key in keys_a - keys_prime:
        fact = normalized_a[key]
        dropped.append(fact)
        if FactNormalizer.is_external(*key):
            external_check.append(fact)

    # Invented facts
    for key in keys_prime - keys_a:
        fact = normalized_prime[key]
        invented.append(fact)
        if FactNormalizer.is_external(*key):
            external_check.append(fact)

    # Check for drifted facts (same subject+attr, different value)
    for subj_attr_a in keys_a:
        subject_a, attr_a, _ = subj_attr_a
        for subj_attr_prime in keys_prime:
            subject_prime, attr_prime, _ = subj_attr_prime
            if subject_a == subject_prime and attr_a == attr_prime:
                if subj_attr_a != subj_attr_prime:
                    # Same subject+attr, different value
                    drifted.append({
                        "subject": subject_a,
                        "attr": attr_a,
                        "fact_a": normalized_a[subj_attr_a].get("value"),
                        "fact_prime": normalized_prime[subj_attr_prime].get("value")
                    })

    # Determine verdict
    if len(dropped) == 0 and len(invented) == 0 and len(drifted) == 0:
        verdict = "PASS"
    else:
        verdict = "FAIL"

    return {
        "status": "done",
        "verdict": verdict,
        "matched": matched,
        "dropped": dropped,
        "invented": invented,
        "drifted": drifted,
        "external_check": external_check,
        "enforcement": "isolated"
    }

def main():
    parser = argparse.ArgumentParser(description="Deterministic DIFF for pair-verify")
    parser.add_argument("--facts-a", required=True, help="FACTS_A as JSON array")
    parser.add_argument("--facts-prime", required=True, help="FACTS_A_PRIME as JSON array")
    parser.add_argument("--model", help="Claude model (unused, reserved for future LLM fallback)")

    args = parser.parse_args()

    try:
        facts_a = json.loads(args.facts_a)
        facts_prime = json.loads(args.facts_prime)
    except json.JSONDecodeError as e:
        print(json.dumps({
            "status": "failed",
            "error": f"JSON parse error: {e}"
        }))
        return 1

    result = diff_facts(facts_a, facts_prime, args.model)
    print(json.dumps(result, indent=2))

    return 0 if result["verdict"] in ["PASS", "AMEND"] else 1

if __name__ == "__main__":
    sys.exit(main())
