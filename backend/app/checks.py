"""Compliance rules. Pure functions, so the API and the tests share one source of truth."""
import re

LIMITS = {
    "google_search": {"headline": 30, "description": 90},  # from the assignment
    "meta": {"headline": 40, "description": 125},          # the rest are our house limits
    "linkedin": {"headline": 70, "description": 150},
    "retargeting": {"headline": 40, "description": 90},
    "email": {"headline": 60, "description": 600},
    "organic": {"headline": 80, "description": 280},
}

PROMISES = re.compile(
    r"\bguarantee[ds]?\b"
    r"|\byou(?:\s+will|['’]ll)\s+(?:definitely\s+)?(?:be\s+(?:admitted|accepted|hired)"
    r"|get\s+(?:in\b|admitted|hired|a\s+(?:job|raise|promotion))|land|earn|double)"
    r"|\b(?:assured|100%)\s+(?:admission|placement|job)"
    r"|\b(?:admission|placement|job)\s+(?:is\s+)?assured\b",
    re.IGNORECASE,
)


def _strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from _strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from _strings(item)


def check(kind: str, channel: str, content: dict) -> list[str]:
    issues = []
    if any(not text.strip() for text in _strings(content)):
        issues.append("Text fields cannot be empty")
    if kind == "ad":
        for field, limit in LIMITS[channel].items():
            length = len(content.get(field, ""))
            if length > limit:
                issues.append(f"{field.title()} is {length} characters; the limit is {limit}")
    if found := PROMISES.search(" ".join(_strings(content))):
        issues.append(f'Text must not promise admission or outcomes (found "{found.group()}")')
    if kind == "form" and not any(
        f.get("name") == "email_consent" and f.get("type") == "checkbox"
        for f in content.get("fields", [])
    ):
        issues.append("Form needs an email-consent checkbox")
    return issues
