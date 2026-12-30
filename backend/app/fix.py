"""One-click repair of blocked copy. The result still needs human approval."""
import re

from .checks import LIMITS, PROMISES
from .generator import TemplateGenerator, clip


def fix(kind: str, channel: str, content: dict, brief: dict) -> dict:
    safe = TemplateGenerator().generate(kind, channel, brief)
    result = {}
    for key, value in content.items():
        if key == "fields":
            kept = [f for f in value if f["name"] != "email_consent"
                    and f["label"].strip() and not PROMISES.search(f["label"])]
            result[key] = (kept or safe[key][:-1]) + [safe[key][-1]]  # last one is consent
            continue
        sentences = re.split(r"(?<=[.!?])\s+", value)
        text = " ".join(s for s in sentences if not PROMISES.search(s)).strip() or safe[key]
        limit = LIMITS.get(channel, {}).get(key)
        result[key] = clip(text, limit) if limit else text
    return result
