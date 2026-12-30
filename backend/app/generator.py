import json
import logging
import os
import urllib.request
from abc import ABC, abstractmethod

from .checks import LIMITS


class TextGenerator(ABC):
    @abstractmethod
    def generate(self, kind: str, channel: str, brief: dict, variant: int = 0) -> dict: ...


def clip(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[: limit + 1].rsplit(" ", 1)[0][:limit]


class TemplateGenerator(TextGenerator):
    """Offline and deterministic: the same inputs always give the same text."""

    def generate(self, kind, channel, brief, variant=0):
        program, event, title = brief["program"], brief["event_type"], brief["title"]
        when = brief["starts_at"][:16].replace("T", " at ")
        opener = ["Join us", "Save your seat", "Come and ask questions"][variant % 3]
        if kind == "ad":
            headline = [f"{program} {event}", f"Meet {program}", f"Explore {program}"][variant % 3]
            text = f"{opener}: {program} {event}, {when[:10]}. Register free."
            limit = 30 if channel == "google_search" else 40
            return {"headline": clip(headline, limit), "description": clip(text, 90)}
        if kind == "landing":
            return {"headline": title,
                    "subheadline": f"A {event.lower()} about the {program} at Connected University",
                    "body": f"{opener} on {when}. Meet the team and learn about the curriculum, "
                            f"schedule and application steps. Designed for: {brief['audience']}.",
                    "cta": "Register for the event"}
        fields = [("full_name", "Full name", "text"), ("email", "Email", "email"),
                  ("email_consent", "I agree to receive emails about this event", "checkbox")]
        return {"title": f"Register: {title}",
                "fields": [{"name": n, "label": l, "type": t, "required": True} for n, l, t in fields]}


class LlmGenerator(TextGenerator):
    """Writes ads and landing pages with an LLM. Falls back to templates on any failure."""

    def __init__(self, api_key: str, fallback: TextGenerator):
        self.api_key, self.fallback = api_key, fallback

    def generate(self, kind, channel, brief, variant=0):
        safe = self.fallback.generate(kind, channel, brief, variant)
        if kind == "form":  # consent wording is legal text: never model-written
            return safe
        prompt = (f"Write {channel or 'landing page'} copy for this university event: {json.dumps(brief)}. "
                  f"Variant {variant}. Never promise admission or outcomes. Maximum characters per key: "
                  f"{LIMITS.get(channel, {})}. Reply with only JSON using the keys {list(safe)}.")
        model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
        body = {"contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"responseMimeType": "application/json"}}
        request = urllib.request.Request(
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
            json.dumps(body).encode(),
            {"x-goog-api-key": self.api_key, "content-type": "application/json"})
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                parts = json.load(response)["candidates"][0]["content"]["parts"]
            text = "".join(p.get("text", "") for p in parts if not p.get("thought"))
            data = json.loads(text[text.index("{"): text.rindex("}") + 1])
            if set(data) == set(safe) and all(isinstance(v, str) for v in data.values()):
                return data
            logging.warning("LLM returned an unexpected shape; using template")
        except Exception as error:
            logging.warning("Gemini failed (%s %s); using template", type(error).__name__, getattr(error, "code", ""))
        return safe


def get_generator() -> TextGenerator:
    key = os.getenv("GEMINI_API_KEY")
    return LlmGenerator(key, TemplateGenerator()) if key else TemplateGenerator()
