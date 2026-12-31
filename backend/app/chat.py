"""Rule-based reader for plain-language requests. It only fills in a brief: it never approves or launches."""
import re
from datetime import date

EVENTS = {"webinar": "Webinar", "open house": "Open house", "information session": "Information session",
          "info session": "Information session", "campus tour": "Campus tour"}
CHANNEL_WORDS = {"google": "google_search", "meta": "meta", "facebook": "meta", "instagram": "meta",
                 "linkedin": "linkedin", "retargeting": "retargeting", "email": "email", "organic": "organic"}
MONTH = (r"(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|"
         r"sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)")
DAY = r"(\d{1,2})(?:st|nd|rd|th)?"
STOP = r"(?=\s+(?:on|with|at|for|targeting)\b|[,;$]|\.\s|\.?$)"


def _date(text: str, today: date) -> date | None:
    try:
        if m := re.search(r"\b(20\d\d)-(\d\d)-(\d\d)\b", text):
            return date(int(m[1]), int(m[2]), int(m[3]))
        if m := re.search(rf"\b{MONTH}\.?\s+{DAY}\b(?:,?\s*(20\d\d))?", text, re.I):
            month, day, year = m[1], m[2], m[3]
        elif m := re.search(rf"\b{DAY}\s+{MONTH}\b(?:,?\s*(20\d\d))?", text, re.I):
            day, month, year = m[1], m[2], m[3]
        else:
            return None
        number = "jan feb mar apr may jun jul aug sep oct nov dec".split().index(month[:3].lower()) + 1
        found = date(int(year or today.year), number, int(day))
        return found if year or found >= today else found.replace(year=today.year + 1)
    except ValueError:  # for example, Feb 30
        return None


def parse(message: str, today: date) -> dict:
    lower = message.lower()
    event = next((name for word, name in EVENTS.items() if word in lower), None)
    program = re.search(rf"\bfor\s+(?:the\s+|our\s+|an?\s+)?(?![\d$])(.+?){STOP}", message, re.I)
    money = re.search(r"(?:\$|\bbudget(?:\s+of)?\s+)\s*\$?(\d[\d,]*(?:\.\d+)?)\s*(k\b)?", lower)
    goal = re.search(r"\b(\d+)\s+(?:registrations|sign-?ups|attendees)\b|\bgoal(?:\s+of)?\s+(\d+)\b", lower)
    audience = re.search(rf"\btargeting\s+(.+?){STOP}", message, re.I)
    day = _date(message, today)

    found = {"event type": event, "program": program, "date": day, "budget": money}
    if missing := [name for name, value in found.items() if not value]:
        return {"missing": missing}

    hour, minute, assumed = 18, 0, []
    if t := re.search(r"\b(\d{1,2})(?::([0-5]\d))?\s*(am|pm)\b", lower):
        hour, minute = int(t[1]) % 12 + (12 if t[3] == "pm" else 0), int(t[2] or 0)
    elif t := re.search(r"\bat\s+([01]?\d|2[0-3]):([0-5]\d)\b", lower):
        hour, minute = int(t[1]), int(t[2])
    else:
        assumed.append("time 18:00")
    if not goal:
        assumed.append("goal of 100 registrations")
    name = program[1].strip()
    if not audience:
        assumed.append(f"audience: prospective {name} students")

    brief = {"event_type": event, "program": name, "title": f"{name} {event.lower()}",
             "starts_at": f"{day.isoformat()}T{hour:02}:{minute:02}",
             "audience": audience[1].strip() if audience else f"Prospective {name} students",
             "goal": int(goal[1] or goal[2]) if goal else 100,
             "budget": float(money[1].replace(",", "")) * (1000 if money[2] else 1)}
    channels = sorted({key for word, key in CHANNEL_WORDS.items() if re.search(rf"\b{word}\b", lower)})
    return {"missing": [], "brief": brief, "channels": channels, "assumed": assumed}
