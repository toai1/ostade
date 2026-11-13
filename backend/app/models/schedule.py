"""Case schedule (docket) models.

A lawyer keeps their own private docket: hearings, filings, deadlines and
client meetings. Everything is scoped to the owning user and stored in the
local database, exactly like the FileManager library.
"""
from sqlalchemy import Column, Integer, String, DateTime, Text, Boolean, ForeignKey
from sqlalchemy.sql import func

from app.core.database import Base


class CaseEvent(Base):
    """A single item on a lawyer's case schedule."""

    __tablename__ = "case_events"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)
    matter_id = Column(Integer, ForeignKey("matters.id"), index=True, nullable=True)

    title = Column(String(200), nullable=False)
    case_number = Column(String(120))
    category = Column(String(40), default="other", index=True)
    event_type = Column(String(40), default="hearing")

    court = Column(String(200))
    room = Column(String(80))
    client_name = Column(String(150))
    location = Column(String(300))

    starts_at = Column(DateTime, index=True, nullable=False)
    duration_minutes = Column(Integer, default=60)

    status = Column(String(30), default="scheduled", index=True)
    priority = Column(String(20), default="normal")
    reminder_minutes = Column(Integer, default=60)

    notes = Column(Text)
    outcome = Column(Text)

    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class ScheduleNotification(Base):
    """In-app notification generated for an upcoming hearing reminder."""

    __tablename__ = "schedule_notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)
    event_id = Column(Integer, ForeignKey("case_events.id"), index=True, nullable=True)

    kind = Column(String(30), default="reminder")
    title = Column(String(240), nullable=False)
    body = Column(String(600))
    event_at = Column(DateTime, nullable=True)

    is_read = Column(Boolean, default=False, index=True)
    created_at = Column(DateTime, server_default=func.now())


class ScheduleSetting(Base):
    """Per-lawyer notification preferences for the schedule."""

    __tablename__ = "schedule_settings"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, index=True, nullable=False)

    desktop_notifications = Column(Boolean, default=True)
    in_app_toasts = Column(Boolean, default=True)
    sound = Column(Boolean, default=False)
    default_reminder_minutes = Column(Integer, default=60)

    quiet_hours_enabled = Column(Boolean, default=False)
    quiet_from = Column(String(5), default="22:00")
    quiet_to = Column(String(5), default="07:00")

    week_starts_monday = Column(Boolean, default=True)
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
