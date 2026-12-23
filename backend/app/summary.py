"""Write the plain-language summary, with an LLM if one is configured."""
import json
import logging

from .config import OPENAI_API_KEY, OPENAI_MODEL

log = logging.getLogger(__name__)

PROMPT = (
    "Explain these lab results to a patient in plain language, in under 150 words. "
    "Use only the values and statuses given. Do not diagnose, name possible diseases or suggest "
    "treatment. End by advising them to discuss the results with their doctor."
)


def _describe(result: dict) -> str:
    value = f"{result['name']} is {result['status']} at {result['value']:g} {result['unit']}".strip()
    low, high = result["low"], result["high"]
    if low is not None and high is not None:
        return f"{value} (range on report: {low:g} to {high:g})."
    return f"{value} (range on report: {'above' if high is None else 'below'} {low if high is None else high:g})."


def rule_summary(results: list[dict]) -> str:
    outside = [r for r in results if r["status"] != "normal"]
    if not outside:
        return (
            f"All {len(results)} results found are within the ranges printed on the report. "
            "Discuss the full report with your doctor."
        )
    lines = [f"{len(outside)} of {len(results)} results found are outside the ranges printed on the report."]
    lines += [_describe(r) for r in outside]
    lines.append("A result outside its range is not a diagnosis. Discuss it with your doctor.")
    return "\n".join(lines)


def summarize(results: list[dict]) -> tuple[str, str]:
    """Return (summary, source). Falls back to the rule-based summary if the LLM fails.

    Only test names, values and ranges are sent to the LLM, never the report text,
    which can hold the patient's name and contact details.
    """
    if OPENAI_API_KEY:
        try:
            from openai import OpenAI

            response = OpenAI(api_key=OPENAI_API_KEY, timeout=20, max_retries=1).chat.completions.create(
                model=OPENAI_MODEL,
                messages=[
                    {"role": "system", "content": PROMPT},
                    {"role": "user", "content": json.dumps(results)},
                ],
            )
            if text := response.choices[0].message.content:
                return text.strip(), "llm"
        except Exception:
            log.exception("LLM summary failed; using the rule-based summary")
    return rule_summary(results), "rules"
