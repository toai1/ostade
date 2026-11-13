"""Case schedule API.

Lawyers plan their hearings, filings, deadlines and client meetings here.
The docket is private: every query is scoped to the signed-in lawyer.
Reminders are materialised into ``schedule_notifications`` so the desktop app
can show a bell badge, an in-app toast and a native Windows notification.
"""
import re
from datetime import datetime, timedelta, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from pydantic import BaseModel
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth import get_current_user, require_lawyer
from app.core.database import get_db
from app.models.schedule import CaseEvent, ScheduleNotification, ScheduleSetting
from app.models.user import User

router = APIRouter()

# ---------------------------------------------------------------------------
# Reference data shared with the frontend
# ---------------------------------------------------------------------------

CASE_CATEGORIES = [
    {"id": "labor", "label": "Labor & employment", "short": "Labor", "color": "#0f766e"},
    {"id": "family", "label": "Family & personal status", "short": "Family", "color": "#be123c"},
    {"id": "administrative", "label": "Administrative", "short": "Administrative", "color": "#7c3aed"},
    {"id": "criminal", "label": "Criminal", "short": "Criminal", "color": "#b91c1c"},
    {"id": "civil", "label": "Civil", "short": "Civil", "color": "#1d4ed8"},
    {"id": "commercial", "label": "Commercial & corporate", "short": "Commercial", "color": "#a16207"},
    {"id": "real_estate", "label": "Real estate", "short": "Real estate", "color": "#0369a1"},
    {"id": "tax", "label": "Tax & customs", "short": "Tax", "color": "#4d7c0f"},
    {"id": "ip", "label": "Intellectual property", "short": "IP", "color": "#9333ea"},
    {"id": "immigration", "label": "Immigration", "short": "Immigration", "color": "#0e7490"},
    {"id": "other", "label": "Other", "short": "Other", "color": "#475569"},
]
CATEGORY_MAP = {c["id"]: c for c in CASE_CATEGORIES}

EVENT_TYPES = [
    {"id": "hearing", "label": "Court hearing"},
    {"id": "filing", "label": "Filing / submission"},
    {"id": "deadline", "label": "Deadline"},
    {"id": "meeting", "label": "Client meeting"},
    {"id": "consultation", "label": "Consultation"},
    {"id": "appeal", "label": "Appeal"},
    {"id": "execution", "label": "Execution"},
    {"id": "other", "label": "Other"},
]
EVENT_TYPE_MAP = {t["id"]: t for t in EVENT_TYPES}

STATUSES = [
    {"id": "scheduled", "label": "Scheduled"},
    {"id": "completed", "label": "Completed"},
    {"id": "adjourned", "label": "Adjourned"},
    {"id": "cancelled", "label": "Cancelled"},
]

PRIORITIES = [
    {"id": "low", "label": "Low"},
    {"id": "normal", "label": "Normal"},
    {"id": "high", "label": "High"},
    {"id": "critical", "label": "Critical"},
]

REMINDER_OPTIONS = [
    {"id": -1, "label": "No reminder"},
    {"id": 0, "label": "At the start"},
    {"id": 10, "label": "10 minutes before"},
    {"id": 30, "label": "30 minutes before"},
    {"id": 60, "label": "1 hour before"},
    {"id": 120, "label": "2 hours before"},
    {"id": 360, "label": "6 hours before"},
    {"id": 1440, "label": "1 day before"},
    {"id": 2880, "label": "2 days before"},
    {"id": 10080, "label": "1 week before"},
]
REMINDER_VALUES = {r["id"] for r in REMINDER_OPTIONS}

DEFAULT_SETTINGS = {
    "desktop_notifications": True,
    "in_app_toasts": True,
    "sound": False,
    "default_reminder_minutes": 60,
    "quiet_hours_enabled": False,
    "quiet_from": "22:00",
    "quiet_to": "07:00",
    "week_starts_monday": True,
}

NOTIFICATION_HORIZON_DAYS = 120
TIME_RE = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _utcnow() -> datetime:
    return datetime.utcnow()


def to_naive_utc(value: Optional[datetime]) -> Optional[datetime]:
    """Normalise any datetime to naive UTC, which is how we store dates."""
    if value is None:
        return None
    if value.tzinfo is not None:
        return value.astimezone(timezone.utc).replace(tzinfo=None)
    return value


def iso(value: Optional[datetime]) -> Optional[str]:
    return value.isoformat() if value else None


def event_public(event: CaseEvent, conflicts: Optional[List[int]] = None) -> dict:
    duration = event.duration_minutes or 60
    category = CATEGORY_MAP.get(event.category or "other", CATEGORY_MAP["other"])
    event_type = EVENT_TYPE_MAP.get(event.event_type or "other", EVENT_TYPE_MAP["other"])
    return {
        "id": event.id,
        "title": event.title,
        "matter_id": event.matter_id,
        "case_number": event.case_number or "",
        "category": category["id"],
        "category_label": category["short"],
        "category_color": category["color"],
        "event_type": event_type["id"],
        "event_type_label": event_type["label"],
        "court": event.court or "",
        "room": event.room or "",
        "client_name": event.client_name or "",
        "location": event.location or "",
        "starts_at": iso(event.starts_at),
        "ends_at": iso(event.starts_at + timedelta(minutes=duration)) if event.starts_at else None,
        "duration_minutes": duration,
        "status": event.status or "scheduled",
        "priority": event.priority or "normal",
        "reminder_minutes": event.reminder_minutes if event.reminder_minutes is not None else 60,
        "notes": event.notes or "",
        "outcome": event.outcome or "",
        "conflicts": conflicts or [],
        "created_at": iso(event.created_at),
        "updated_at": iso(event.updated_at),
    }


def notification_public(item: ScheduleNotification) -> dict:
    return {
        "id": item.id,
        "event_id": item.event_id,
        "kind": item.kind,
        "title": item.title,
        "body": item.body or "",
        "event_at": iso(item.event_at),
        "is_read": bool(item.is_read),
        "created_at": iso(item.created_at),
    }


def compute_conflicts(events: List[CaseEvent]) -> dict:
    """Return ``{event_id: [other_event_ids]}`` for overlapping events."""
    conflicts = {event.id: [] for event in events}
    intervals = []
    for event in events:
        if (event.status or "scheduled") == "cancelled" or not event.starts_at:
            continue
        end = event.starts_at + timedelta(minutes=event.duration_minutes or 60)
        intervals.append((event.id, event.starts_at, end))
    intervals.sort(key=lambda row: row[1])
    for i in range(len(intervals)):
        left_id, left_start, left_end = intervals[i]
        for j in range(i + 1, len(intervals)):
            right_id, right_start, right_end = intervals[j]
            if right_start >= left_end:
                break
            if left_start < right_end and right_start < left_end:
                conflicts[left_id].append(right_id)
                conflicts[right_id].append(left_id)
    return conflicts


def human_gap(minutes: int) -> str:
    """Turn a minute offset into a short human phrase."""
    if minutes < -1:
        gap = abs(minutes)
        if gap < 60:
            return f"started {gap} min ago"
        if gap < 1440:
            return f"started {gap // 60} h ago"
        return f"started {gap // 1440} d ago"
    if minutes <= 1:
        return "starting now"
    if minutes < 60:
        return f"in {minutes} min"
    if minutes < 1440:
        hours, rest = divmod(minutes, 60)
        return f"in {hours} h" + (f" {rest} min" if rest else "")
    days, rest = divmod(minutes, 1440)
    hours = rest // 60
    return f"in {days} d" + (f" {hours} h" if hours else "")


def build_reminder(event: CaseEvent, now: datetime) -> tuple:
    category = CATEGORY_MAP.get(event.category or "other", CATEGORY_MAP["other"])
    event_type = EVENT_TYPE_MAP.get(event.event_type or "other", EVENT_TYPE_MAP["other"])
    gap = int(round((event.starts_at - now).total_seconds() / 60))
    parts = [event_type["label"], category["short"]]
    if event.court:
        parts.append(event.court)
    if event.room:
        parts.append(f"room {event.room}")
    body = " · ".join(parts) + f" — {human_gap(gap)}"
    title = f"Reminder: {event.title}"[:240]
    return title, body[:600]


async def ensure_reminders(db: AsyncSession, user_id: int) -> int:
    """Materialise due reminders. Returns how many were created."""
    now = _utcnow()
    horizon = now + timedelta(days=NOTIFICATION_HORIZON_DAYS)
    events = (
        await db.execute(
            select(CaseEvent).where(
                CaseEvent.user_id == user_id,
                CaseEvent.status == "scheduled",
                CaseEvent.reminder_minutes >= 0,
                CaseEvent.starts_at >= now - timedelta(days=1),
                CaseEvent.starts_at <= horizon,
            )
        )
    ).scalars().all()
    if not events:
        return 0

    rows = (
        await db.execute(
            select(ScheduleNotification.event_id, ScheduleNotification.event_at).where(
                ScheduleNotification.user_id == user_id,
                ScheduleNotification.kind == "reminder",
            )
        )
    ).all()
    existing = {(row[0], row[1].isoformat() if row[1] else None) for row in rows}

    created = 0
    for event in events:
        reminder = event.reminder_minutes or 0
        remind_at = event.starts_at - timedelta(minutes=reminder)
        if now < remind_at:
            continue
        key = (event.id, event.starts_at.isoformat())
        if key in existing:
            continue
        title, body = build_reminder(event, now)
        db.add(
            ScheduleNotification(
                user_id=user_id,
                event_id=event.id,
                kind="reminder",
                title=title,
                body=body,
                event_at=event.starts_at,
                is_read=False,
            )
        )
        existing.add(key)
        created += 1
    if created:
        await db.commit()
    return created


def clean_text(value: Optional[str], limit: int) -> str:
    return (value or "").strip()[:limit]


# ---------------------------------------------------------------------------
# Payloads
# ---------------------------------------------------------------------------


class EventPayload(BaseModel):
    title: str
    starts_at: datetime
    matter_id: Optional[int] = None
    case_number: Optional[str] = None
    category: Optional[str] = "other"
    event_type: Optional[str] = "hearing"
    court: Optional[str] = None
    room: Optional[str] = None
    client_name: Optional[str] = None
    location: Optional[str] = None
    duration_minutes: Optional[int] = 60
    status: Optional[str] = "scheduled"
    priority: Optional[str] = "normal"
    reminder_minutes: Optional[int] = 60
    notes: Optional[str] = None
    outcome: Optional[str] = None


class StatusPayload(BaseModel):
    status: str
    outcome: Optional[str] = None


class ReadPayload(BaseModel):
    ids: Optional[List[int]] = None
    all: Optional[bool] = False


class SettingsPayload(BaseModel):
    desktop_notifications: Optional[bool] = None
    in_app_toasts: Optional[bool] = None
    sound: Optional[bool] = None
    default_reminder_minutes: Optional[int] = None
    quiet_hours_enabled: Optional[bool] = None
    quiet_from: Optional[str] = None
    quiet_to: Optional[str] = None
    week_starts_monday: Optional[bool] = None


def apply_payload(event: CaseEvent, payload: EventPayload) -> None:
    title = clean_text(payload.title, 200)
    if len(title) < 2:
        raise HTTPException(status_code=400, detail="Give the case a title of at least 2 characters")

    starts_at = to_naive_utc(payload.starts_at)
    if starts_at is None:
        raise HTTPException(status_code=400, detail="A date and time is required")

    category = payload.category if payload.category in CATEGORY_MAP else "other"
    event_type = payload.event_type if payload.event_type in EVENT_TYPE_MAP else "other"
    statuses = {s["id"] for s in STATUSES}
    status = payload.status if payload.status in statuses else "scheduled"
    priorities = {p["id"] for p in PRIORITIES}
    priority = payload.priority if payload.priority in priorities else "normal"

    try:
        duration = int(payload.duration_minutes or 60)
    except (TypeError, ValueError):
        duration = 60
    duration = max(5, min(duration, 1440))

    try:
        reminder = int(payload.reminder_minutes if payload.reminder_minutes is not None else 60)
    except (TypeError, ValueError):
        reminder = 60
    if reminder not in REMINDER_VALUES:
        reminder = min(max(reminder, -1), 20160)

    event.title = title
    event.starts_at = starts_at
    event.matter_id = payload.matter_id
    event.case_number = clean_text(payload.case_number, 120) or None
    event.category = category
    event.event_type = event_type
    event.court = clean_text(payload.court, 200) or None
    event.room = clean_text(payload.room, 80) or None
    event.client_name = clean_text(payload.client_name, 150) or None
    event.location = clean_text(payload.location, 300) or None
    event.duration_minutes = duration
    event.status = status
    event.priority = priority
    event.reminder_minutes = reminder
    event.notes = clean_text(payload.notes, 4000) or None
    event.outcome = clean_text(payload.outcome, 2000) or None


# ---------------------------------------------------------------------------
# Reference + CRUD
# ---------------------------------------------------------------------------


@router.get("/meta")
async def schedule_meta(current_user: User = Depends(get_current_user)):
    await require_lawyer(current_user)
    return {
        "categories": CASE_CATEGORIES,
        "event_types": EVENT_TYPES,
        "statuses": STATUSES,
        "priorities": PRIORITIES,
        "reminders": REMINDER_OPTIONS,
    }


@router.get("/events")
async def list_events(
    start: Optional[datetime] = Query(default=None),
    end: Optional[datetime] = Query(default=None),
    category: Optional[str] = Query(default=None),
    status: Optional[str] = Query(default=None),
    matter_id: Optional[int] = Query(default=None),
    q: Optional[str] = Query(default=None),
    limit: int = Query(default=1000, ge=1, le=2000),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await require_lawyer(current_user)
    stmt = select(CaseEvent).where(CaseEvent.user_id == current_user.id)
    if start is not None:
        stmt = stmt.where(CaseEvent.starts_at >= to_naive_utc(start))
    if end is not None:
        stmt = stmt.where(CaseEvent.starts_at <= to_naive_utc(end))
    if category and category in CATEGORY_MAP:
        stmt = stmt.where(CaseEvent.category == category)
    if status:
        stmt = stmt.where(CaseEvent.status == status)
    if matter_id is not None:
        stmt = stmt.where(CaseEvent.matter_id == matter_id)
    if q:
        needle = f"%{q.strip()}%"
        stmt = stmt.where(
            or_(
                CaseEvent.title.ilike(needle),
                CaseEvent.case_number.ilike(needle),
                CaseEvent.client_name.ilike(needle),
                CaseEvent.court.ilike(needle),
                CaseEvent.notes.ilike(needle),
            )
        )
    stmt = stmt.order_by(CaseEvent.starts_at.asc(), CaseEvent.id.asc()).limit(limit)
    events = (await db.execute(stmt)).scalars().all()
    conflicts = compute_conflicts(events)
    return {
        "events": [event_public(event, conflicts.get(event.id, [])) for event in events],
        "count": len(events),
    }


@router.post("/events", status_code=201)
async def create_event(
    payload: EventPayload,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await require_lawyer(current_user)
    event = CaseEvent(user_id=current_user.id)
    apply_payload(event, payload)
    db.add(event)
    await db.commit()
    await db.refresh(event)
    return {"event": event_public(event)}


@router.get("/events/{event_id}")
async def get_event(
    event_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await require_lawyer(current_user)
    event = await _owned_event(db, current_user.id, event_id)
    return {"event": event_public(event)}


@router.put("/events/{event_id}")
async def update_event(
    event_id: int,
    payload: EventPayload,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await require_lawyer(current_user)
    event = await _owned_event(db, current_user.id, event_id)
    apply_payload(event, payload)
    await db.commit()
    await db.refresh(event)
    return {"event": event_public(event)}


@router.post("/events/{event_id}/status")
async def set_status(
    event_id: int,
    payload: StatusPayload,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await require_lawyer(current_user)
    statuses = {s["id"] for s in STATUSES}
    if payload.status not in statuses:
        raise HTTPException(status_code=400, detail="Unknown status")
    event = await _owned_event(db, current_user.id, event_id)
    event.status = payload.status
    if payload.outcome is not None:
        event.outcome = clean_text(payload.outcome, 2000) or None
    await db.commit()
    await db.refresh(event)
    return {"event": event_public(event)}


@router.delete("/events/{event_id}", status_code=204)
async def delete_event(
    event_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await require_lawyer(current_user)
    event = await _owned_event(db, current_user.id, event_id)
    notes = await db.execute(
        select(ScheduleNotification).where(
            ScheduleNotification.user_id == current_user.id,
            ScheduleNotification.event_id == event_id,
        )
    )
    for item in notes.scalars().all():
        await db.delete(item)
    await db.delete(event)
    await db.commit()
    return Response(status_code=204)


async def _owned_event(db: AsyncSession, user_id: int, event_id: int) -> CaseEvent:
    event = (
        await db.execute(
            select(CaseEvent).where(CaseEvent.id == event_id, CaseEvent.user_id == user_id)
        )
    ).scalar_one_or_none()
    if not event:
        raise HTTPException(status_code=404, detail="That hearing is not on your schedule")
    return event


# ---------------------------------------------------------------------------
# Dashboard summary
# ---------------------------------------------------------------------------


@router.get("/summary")
async def summary(
    tz_offset: int = Query(default=0, ge=-840, le=840),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Counts for the schedule header.

    ``tz_offset`` is the value of ``new Date().getTimezoneOffset()`` from the
    browser, so "today" follows the lawyer's local day rather than UTC.
    """
    await require_lawyer(current_user)
    now = _utcnow()
    offset = timedelta(minutes=tz_offset)
    local_now = now - offset
    local_day = local_now.replace(hour=0, minute=0, second=0, microsecond=0)
    today_start = local_day + offset
    tomorrow_start = today_start + timedelta(days=1)
    week_end = today_start + timedelta(days=7)
    month_start = local_day.replace(day=1) + offset
    next_month = (local_day.replace(day=1) + timedelta(days=32)).replace(day=1) + offset

    events = (
        await db.execute(
            select(CaseEvent).where(CaseEvent.user_id == current_user.id)
        )
    ).scalars().all()

    scheduled = [e for e in events if (e.status or "scheduled") == "scheduled"]
    by_category = {}
    for event in scheduled:
        by_category[event.category or "other"] = by_category.get(event.category or "other", 0) + 1

    upcoming = [e for e in scheduled if e.starts_at >= now]
    upcoming.sort(key=lambda e: e.starts_at)

    conflicts = compute_conflicts(
        [e for e in scheduled if now - timedelta(days=1) <= e.starts_at <= now + timedelta(days=90)]
    )
    conflict_pairs = sum(len(v) for v in conflicts.values()) // 2

    return {
        "today": len([e for e in scheduled if today_start <= e.starts_at < tomorrow_start]),
        "tomorrow": len([e for e in scheduled if tomorrow_start <= e.starts_at < tomorrow_start + timedelta(days=1)]),
        "next_7_days": len([e for e in scheduled if now <= e.starts_at < week_end]),
        "overdue": len([e for e in scheduled if e.starts_at < now]),
        "completed_this_month": len(
            [e for e in events if (e.status or "") == "completed" and month_start <= e.starts_at < next_month]
        ),
        "total": len(events),
        "by_category": by_category,
        "conflicts": conflict_pairs,
        "next": event_public(upcoming[0]) if upcoming else None,
    }


# ---------------------------------------------------------------------------
# Notifications
# ---------------------------------------------------------------------------


@router.get("/notifications")
async def list_notifications(
    limit: int = Query(default=40, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await require_lawyer(current_user)
    created = await ensure_reminders(db, current_user.id)
    rows = (
        await db.execute(
            select(ScheduleNotification)
            .where(ScheduleNotification.user_id == current_user.id)
            .order_by(ScheduleNotification.created_at.desc(), ScheduleNotification.id.desc())
            .limit(limit)
        )
    ).scalars().all()
    unread = (
        await db.execute(
            select(func.count(ScheduleNotification.id)).where(
                ScheduleNotification.user_id == current_user.id,
                ScheduleNotification.is_read == False,  # noqa: E712
            )
        )
    ).scalar() or 0
    return {
        "notifications": [notification_public(item) for item in rows],
        "unread": unread,
        "created": created,
    }


@router.post("/notifications/read")
async def read_notifications(
    payload: ReadPayload,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await require_lawyer(current_user)
    stmt = select(ScheduleNotification).where(ScheduleNotification.user_id == current_user.id)
    if not payload.all:
        if not payload.ids:
            return {"updated": 0}
        stmt = stmt.where(ScheduleNotification.id.in_(payload.ids))
    items = (await db.execute(stmt)).scalars().all()
    for item in items:
        item.is_read = True
    if items:
        await db.commit()
    return {"updated": len(items)}


@router.delete("/notifications", status_code=204)
async def clear_notifications(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await require_lawyer(current_user)
    items = (
        await db.execute(
            select(ScheduleNotification).where(ScheduleNotification.user_id == current_user.id)
        )
    ).scalars().all()
    for item in items:
        await db.delete(item)
    await db.commit()
    return Response(status_code=204)


# ---------------------------------------------------------------------------
# Notification settings
# ---------------------------------------------------------------------------


async def _settings_row(db: AsyncSession, user_id: int) -> ScheduleSetting:
    row = (
        await db.execute(select(ScheduleSetting).where(ScheduleSetting.user_id == user_id))
    ).scalar_one_or_none()
    if row is None:
        row = ScheduleSetting(user_id=user_id, **DEFAULT_SETTINGS)
        db.add(row)
        await db.commit()
        await db.refresh(row)
    return row


def settings_public(row: ScheduleSetting) -> dict:
    return {
        "desktop_notifications": bool(row.desktop_notifications),
        "in_app_toasts": bool(row.in_app_toasts),
        "sound": bool(row.sound),
        "default_reminder_minutes": row.default_reminder_minutes if row.default_reminder_minutes is not None else 60,
        "quiet_hours_enabled": bool(row.quiet_hours_enabled),
        "quiet_from": row.quiet_from or "22:00",
        "quiet_to": row.quiet_to or "07:00",
        "week_starts_monday": bool(row.week_starts_monday),
    }


@router.get("/settings")
async def get_settings(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await require_lawyer(current_user)
    row = await _settings_row(db, current_user.id)
    return {"settings": settings_public(row)}


@router.put("/settings")
async def update_settings(
    payload: SettingsPayload,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await require_lawyer(current_user)
    row = await _settings_row(db, current_user.id)
    data = payload.model_dump(exclude_unset=True)
    for field in ("desktop_notifications", "in_app_toasts", "sound", "quiet_hours_enabled", "week_starts_monday"):
        if field in data and data[field] is not None:
            setattr(row, field, bool(data[field]))
    if data.get("default_reminder_minutes") is not None:
        value = int(data["default_reminder_minutes"])
        row.default_reminder_minutes = value if value in REMINDER_VALUES else 60
    for field in ("quiet_from", "quiet_to"):
        value = (data.get(field) or "").strip()
        if value:
            if not TIME_RE.match(value):
                raise HTTPException(status_code=400, detail="Quiet hours must use the HH:MM format")
            setattr(row, field, value)
    await db.commit()
    await db.refresh(row)
    return {"settings": settings_public(row)}


# ---------------------------------------------------------------------------
# Calendar export
# ---------------------------------------------------------------------------


def _ics_escape(value: Optional[str]) -> str:
    return (
        (value or "")
        .replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\r\n", "\\n")
        .replace("\n", "\\n")
    )


@router.get("/export.ics")
async def export_ics(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await require_lawyer(current_user)
    events = (
        await db.execute(
            select(CaseEvent)
            .where(CaseEvent.user_id == current_user.id, CaseEvent.status != "cancelled")
            .order_by(CaseEvent.starts_at.asc())
        )
    ).scalars().all()

    stamp = _utcnow().strftime("%Y%m%dT%H%M%SZ")
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Ostade//Case Schedule//EN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        "X-WR-CALNAME:Ostade Case Schedule",
    ]
    for event in events:
        if not event.starts_at:
            continue
        duration = event.duration_minutes or 60
        category = CATEGORY_MAP.get(event.category or "other", CATEGORY_MAP["other"])
        event_type = EVENT_TYPE_MAP.get(event.event_type or "other", EVENT_TYPE_MAP["other"])
        description_parts = [f"Category: {category['label']}", f"Type: {event_type['label']}"]
        if event.case_number:
            description_parts.append(f"Case number: {event.case_number}")
        if event.client_name:
            description_parts.append(f"Client: {event.client_name}")
        if event.court:
            description_parts.append(f"Court: {event.court}")
        if event.room:
            description_parts.append(f"Room: {event.room}")
        if event.notes:
            description_parts.append(f"Notes: {event.notes}")
        location = " · ".join(part for part in [event.court, event.room, event.location] if part)
        lines.extend(
            [
                "BEGIN:VEVENT",
                f"UID:ostade-{event.id}@ostade.app",
                f"DTSTAMP:{stamp}",
                f"DTSTART:{event.starts_at.strftime('%Y%m%dT%H%M%SZ')}",
                f"DTEND:{(event.starts_at + timedelta(minutes=duration)).strftime('%Y%m%dT%H%M%SZ')}",
                f"SUMMARY:{_ics_escape(event.title)}",
                f"DESCRIPTION:{_ics_escape(chr(10).join(description_parts))}",
                f"LOCATION:{_ics_escape(location)}",
                f"STATUS:{'CONFIRMED' if (event.status or '') == 'scheduled' else 'TENTATIVE'}",
                "END:VEVENT",
            ]
        )
    lines.append("END:VCALENDAR")
    body = "\r\n".join(lines) + "\r\n"
    return Response(
        content=body.encode("utf-8"),
        media_type="text/calendar; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="ostade-case-schedule.ics"'},
    )
