#!/usr/bin/env python3
"""
Isolated fY node for pair-verify.
Enforces boundary: takes ONLY output b and the fY instruction.
Calls Claude API in a fresh context (no prior conversation).
Returns: a' + extracted facts as JSON.

Usage:
  python3 scripts/fy.py --output <b_text> --model <model_id> [--api-key <key>]

Output (JSON):
  {
    "status": "done" | "failed",
    "a_prime": "<reconstructed input>",
    "facts": [
      {"subject": "...", "attr": "...", "value": "..."},
      ...
    ],
    "error": "<if status=failed>"
  }
"""

import json
import sys
import argparse
import os
from anthropic import Anthropic

def run_fy(output_b: str, model: str = "claude-opus-5-5") -> dict:
    """Run fY in isolation: reconstruct input from output only."""

    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        return {"status": "failed", "error": "ANTHROPIC_API_KEY not set"}

    client = Anthropic()

    # Strict fY instruction: b ONLY
    fy_prompt = f"""You receive ONLY an output. Your task: reconstruct the original input from this output alone.

OUTPUT b:
{output_b}

TASK:
1. Reconstruct the original input (a') using ONLY what this output contains.
2. Do NOT guess what might have been in the original. Absent in b → absent in a'.
3. List every atomic fact in your reconstruction as JSON: [{{"subject": "...", "attr": "...", "value": "..."}}]

RETURN (JSON only, no prose):
{{
  "a_prime": "<your reconstruction of the original input>",
  "facts": [
    {{"subject": "...", "attr": "...", "value": "..."}},
    ...
  ]
}}"""

    try:
        # Fresh API call, no prior context
        message = client.messages.create(
            model=model,
            max_tokens=4096,
            messages=[
                {"role": "user", "content": fy_prompt}
            ]
        )

        response_text = message.content[0].text

        # Extract JSON from response
        try:
            # Find JSON block
            start = response_text.find("{")
            end = response_text.rfind("}") + 1
            if start >= 0 and end > start:
                json_str = response_text[start:end]
                result = json.loads(json_str)
                result["status"] = "done"
                return result
            else:
                return {
                    "status": "failed",
                    "error": "No JSON found in response",
                    "response": response_text
                }
        except json.JSONDecodeError as e:
            return {
                "status": "failed",
                "error": f"JSON parse error: {e}",
                "response": response_text
            }

    except Exception as e:
        return {
            "status": "failed",
            "error": str(e)
        }

def main():
    parser = argparse.ArgumentParser(description="Isolated fY node for pair-verify")
    parser.add_argument("--output", required=True, help="Output b (text)")
    parser.add_argument("--model", default="claude-opus-5-5", help="Claude model ID")
    parser.add_argument("--api-key", help="API key (defaults to ANTHROPIC_API_KEY env var)")

    args = parser.parse_args()

    if args.api_key:
        os.environ["ANTHROPIC_API_KEY"] = args.api_key

    result = run_fy(args.output, args.model)
    print(json.dumps(result, indent=2))

    return 0 if result["status"] == "done" else 1

if __name__ == "__main__":
    sys.exit(main())
