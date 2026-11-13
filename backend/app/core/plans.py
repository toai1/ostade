"""Plan helpers shared by the API.

A member gets a seven-day Pro trial. ``User.plan`` keeps the real subscription
(``free``, ``pro``, ``enterprise``); the trial is a separate window in
``trial_ends_at`` so a paid plan is never overwritten when the trial expires.
"""

from datetime import datetime, timedelta
from typing import Optional

TRIAL_DAYS = 7
TRIAL_PLAN = "pro"  # the trial unlocks Pro limits


def trial_days_left(user, now: Optional[datetime] = None) -> int:
    ends = getattr(user, "trial_ends_at", None)
    if not ends:
        return 0
    now = now or datetime.utcnow()
    if ends <= now:
        return 0
    seconds = (ends - now).total_seconds()
    # Round up so the last partial day still shows as "1 day left".
    return max(1, int((seconds + 86399) // 86400))


def trial_active(user, now: Optional[datetime] = None) -> bool:
    ends = getattr(user, "trial_ends_at", None)
    if not ends:
        return False
    return ends > (now or datetime.utcnow())


def effective_plan(user) -> str:
    """The plan whose limits apply right now."""
    plan = (getattr(user, "plan", None) or "free").lower()
    if plan in ("pro", "enterprise"):
        return plan
    if trial_active(user):
        return TRIAL_PLAN
    return plan


def plan_label(plan: str) -> str:
    return {
        "free": "Free",
        "trial": "Trial",
        "basic": "Basic",
        "pro": "Pro",
        "enterprise": "Enterprise",
    }.get((plan or "free").lower(), "Free")


def start_trial(user, now: Optional[datetime] = None) -> None:
    """Idempotent: only sets the window the first time."""
    if getattr(user, "trial_ends_at", None) is None:
        user.trial_ends_at = (now or datetime.utcnow()) + timedelta(days=TRIAL_DAYS)
