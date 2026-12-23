"""Find test results in report text.

A line counts as a result only if it has a name, a value and a reference range.
The range printed on the report is the one used, because ranges differ between
labs and by age and sex. The app never supplies a range of its own.
"""
import re

NUMBER = r"\d[\d,]*(?:\.\d+)?"
FLAG = r"(?:\s*\(?\b(?:High|Low|H|L)\b\)?)?"
UNIT = r"(?:\s*(?P<unit>(?:x\s?)?10\^\d+/\w+|[A-Za-zµ%/][\w%µ/.^]*))?"
RANGE = (
    rf"[\[(]?\s*(?:(?P<low>{NUMBER})\s*(?:-|–|to)\s*(?P<high>{NUMBER})"
    rf"|(?:<=?|up\s?to)\s*(?P<max>{NUMBER})|>=?\s*(?P<min>{NUMBER}))(?![\d/-])\s*[\])]?"
)
LINE = re.compile(
    rf"^\s*(?P<name>[A-Za-z0-9][A-Za-z0-9 ,.()/%-]*?)\s*(?::\s*|\s+)(?P<value>{NUMBER}){FLAG}"
    rf"{UNIT}{FLAG}\s+{RANGE}\s*(?P<unit_after>[A-Za-zµ%][\w%µ/.^]*)?",
    re.IGNORECASE,
)
NOT_A_TEST = re.compile(r"\b(phone|tel|mobile|date|dob|age|page|patient|sample|address|time|reg|id)\b", re.I)


def _number(text: str | None) -> float | None:
    return float(text.replace(",", "")) if text else None


def _status(value: float, low: float | None, high: float | None) -> str:
    if low is not None and value < low:
        return "low"
    if high is not None and value > high:
        return "high"
    return "normal"


def parse_results(text: str) -> list[dict]:
    results, seen = [], set()
    for line in text.splitlines():
        match = LINE.match(line)
        if not match:
            continue
        name = re.sub(r"\s+", " ", match["name"]).strip(" .,-")
        if not re.search("[A-Za-z]", name) or NOT_A_TEST.search(name) or name.lower() in seen:
            continue
        value = _number(match["value"])
        low = _number(match["low"] or match["min"])
        high = _number(match["high"] or match["max"])
        if low is not None and high is not None and low > high:
            continue
        seen.add(name.lower())
        results.append(
            {
                "name": name,
                "value": value,
                "unit": match["unit"] or match["unit_after"] or "",
                "low": low,
                "high": high,
                "status": _status(value, low, high),
            }
        )
    return results
