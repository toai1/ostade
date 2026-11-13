"""Algerian procedural deadline presets.

These are *calculators*, not legal advice. Each preset carries a source note and
is deliberately editable in the UI: a lawyer must confirm the period against the
text that applies to their file. Business-day mode follows the Algerian working
week (Friday and Saturday are the weekend).
"""
from datetime import datetime, timedelta
from typing import Optional

# Public holidays that fall on fixed dates. Religious holidays move each year,
# so the UI asks the lawyer to confirm the computed date around those periods.
FIXED_HOLIDAYS = {
    (1, 1): "New Year",
    (5, 1): "Labour Day",
    (7, 5): "Independence Day",
    (11, 1): "Revolution Day",
}

DEADLINE_PRESETS = [
    {
        "id": "civil_appeal",
        "label": "Civil appeal (appel)",
        "label_fr": "Appel civil",
        "label_ar": "استئناف مدني",
        "days": 30,
        "from_event": "notification",
        "category": "civil",
        "note": "Appeal period in civil matters, counted from notification of the judgment.",
    },
    {
        "id": "commercial_appeal",
        "label": "Commercial appeal",
        "label_fr": "Appel commercial",
        "label_ar": "استئناف تجاري",
        "days": 30,
        "from_event": "notification",
        "category": "commercial",
        "note": "Appeal period in commercial matters, counted from notification.",
    },
    {
        "id": "labor_appeal",
        "label": "Labour appeal",
        "label_fr": "Appel prud'homal",
        "label_ar": "استئناف اجتماعي",
        "days": 10,
        "from_event": "notification",
        "category": "labor",
        "note": "Labour judgments are commonly subject to a short appeal window. Confirm the current period with the court.",
    },
    {
        "id": "administrative_appeal",
        "label": "Administrative appeal",
        "label_fr": "Appel administratif",
        "label_ar": "استئناف إداري",
        "days": 30,
        "from_event": "notification",
        "category": "administrative",
        "note": "Appeal period before the administrative court, from notification.",
    },
    {
        "id": "criminal_appeal",
        "label": "Criminal appeal",
        "label_fr": "Appel pénal",
        "label_ar": "استئناف جنائي",
        "days": 10,
        "from_event": "judgment",
        "category": "criminal",
        "note": "Criminal appeal window, counted from the judgment / notification.",
    },
    {
        "id": "opposition",
        "label": "Opposition to a default judgment",
        "label_fr": "Opposition à un jugement par défaut",
        "label_ar": "الاعتراض على حكم غيابي",
        "days": 15,
        "from_event": "notification",
        "category": "civil",
        "note": "Opposition window against a judgment rendered by default.",
    },
    {
        "id": "cassation_civil",
        "label": "Cassation (civil / commercial)",
        "label_fr": "Pourvoi en cassation (civil / commercial)",
        "label_ar": "الطعن بالنقض (مدني / تجاري)",
        "days": 60,
        "from_event": "notification",
        "category": "civil",
        "note": "Cassation period in civil and commercial matters, from notification.",
    },
    {
        "id": "cassation_criminal",
        "label": "Cassation (criminal)",
        "label_fr": "Pourvoi en cassation (pénal)",
        "label_ar": "الطعن بالنقض (جنائي)",
        "days": 8,
        "from_event": "judgment",
        "category": "criminal",
        "note": "Criminal cassation window. Confirm before relying on it.",
    },
    {
        "id": "execution",
        "label": "Execution / enforcement step",
        "label_fr": "Exécution",
        "label_ar": "التنفيذ",
        "days": 15,
        "from_event": "notification",
        "category": "civil",
        "note": "Typical follow-up window for an enforcement step. Adjust to the order being enforced.",
    },
]

PRESET_MAP = {preset["id"]: preset for preset in DEADLINE_PRESETS}


def is_working_day(day: datetime) -> bool:
    # Algeria: Friday (4) and Saturday (5) are the weekend.
    return day.weekday() not in (4, 5) and (day.month, day.day) not in FIXED_HOLIDAYS


def add_days(start: datetime, days: int, business_days: bool = False) -> datetime:
    """Return the end of the deadline day (17:00 local) ``days`` later."""
    if days < 0:
        raise ValueError("Deadline days cannot be negative")
    current = start
    if business_days:
        added = 0
        while added < days:
            current += timedelta(days=1)
            if is_working_day(current):
                added += 1
    else:
        current = current + timedelta(days=days)
    return current.replace(hour=17, minute=0, second=0, microsecond=0)


def compute_deadline(
    start: datetime,
    preset_id: Optional[str] = None,
    days: Optional[int] = None,
    business_days: bool = False,
) -> dict:
    preset = PRESET_MAP.get((preset_id or "").strip())
    count = days if days is not None else (preset["days"] if preset else None)
    if count is None:
        raise ValueError("Provide a known preset or a number of days")
    count = max(1, min(int(count), 3650))
    due = add_days(start, count, business_days=business_days)
    return {
        "preset": preset["id"] if preset else "custom",
        "label": preset["label"] if preset else f"{count} days",
        "days": count,
        "business_days": bool(business_days),
        "start": start.isoformat(),
        "due": due.isoformat(),
        "note": preset["note"] if preset else "Custom period entered by the lawyer.",
        "disclaimer": (
            "Computational aid only. Verify the period against the applicable "
            "procedural text and the date notification was served."
        ),
    }
