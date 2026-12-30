# id: (label, cost per registration in USD, share of paid budget, reason)
CHANNELS = {
    "google_search": ("Google Search", 45, 0.35, "Reaches people already searching for this program"),
    "meta": ("Meta", 30, 0.25, "Broad, interest-based reach at a moderate cost"),
    "linkedin": ("LinkedIn", 80, 0.20, "Targets job titles and seniority; costly but precise"),
    "retargeting": ("Retargeting", 25, 0.10, "Brings back visitors who viewed the program page"),
    "email": ("Email", 8, 0.05, "Invites opted-in inquirers who already know us"),
    "organic": ("Organic social", 15, 0.05, "Low-cost awareness; budget covers content production"),
}


def recommend(brief: dict) -> list[dict]:
    audiences = {
        "google_search": f"People searching for {brief['program']}",
        "meta": brief["audience"],
        "linkedin": f"Professionals matching: {brief['audience']}",
        "retargeting": f"Past visitors to the {brief['program']} page",
        "email": "Opted-in inquiry list",
        "organic": "Followers of Connected University",
    }
    return [
        {"channel": key, "name": name, "cpr": cpr, "reason": reason, "audience": audiences[key],
         "budget": round(brief["budget"] * share, 2), "selected": False}
        for key, (name, cpr, share, reason) in CHANNELS.items()
    ]
