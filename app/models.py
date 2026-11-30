from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


def _now() -> datetime:
    return datetime.utcnow()


class Meeting(Base):
    __tablename__ = "meetings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(200), default="Untitled meeting")
    language_note: Mapped[str] = mapped_column(String(120), default="")
    transcript: Mapped[str] = mapped_column(Text, default="")
    organiser_name: Mapped[str] = mapped_column(String(120), default="Organiser")
    organiser_email: Mapped[str] = mapped_column(String(200), default="organiser@example.com")
    consent_accepted: Mapped[bool] = mapped_column(Boolean, default=False)
    status: Mapped[str] = mapped_column(String(40), default="draft")  # draft|extracted|approved|distributed|deleted
    next_meeting_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now)
    audio_discarded: Mapped[bool] = mapped_column(Boolean, default=True)

    tasks: Mapped[list[Task]] = relationship(back_populates="meeting", cascade="all, delete-orphan")
    audit_events: Mapped[list[AuditEvent]] = relationship(back_populates="meeting", cascade="all, delete-orphan")


class Task(Base):
    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    meeting_id: Mapped[int] = mapped_column(ForeignKey("meetings.id"))
    title: Mapped[str] = mapped_column(String(400))
    owner_name: Mapped[str] = mapped_column(String(120), default="")
    owner_email: Mapped[str] = mapped_column(String(200), default="")
    deadline: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    status: Mapped[str] = mapped_column(
        String(40), default="pending_approval"
    )  # pending_approval|approved|accepted|declined|done|blocked|escalated|slipped
    source_quote: Mapped[str] = mapped_column(Text, default="")
    confidence: Mapped[float] = mapped_column(Float, default=0.5)
    unclear_fields: Mapped[str] = mapped_column(String(200), default="")  # comma: owner,deadline
    blocker_reason: Mapped[str] = mapped_column(Text, default="")
    accept_token: Mapped[str] = mapped_column(String(64), default="")
    ignored_nudges: Mapped[int] = mapped_column(Integer, default=0)
    helper_type: Mapped[str] = mapped_column(String(40), default="")  # outreach|schedule|report|""
    verdict: Mapped[str] = mapped_column(String(40), default="commit")
    tier: Mapped[int] = mapped_column(Integer, default=1)
    xai_json: Mapped[str] = mapped_column(Text, default="")  # SafeO-style XAI + evidence blob
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=_now, onupdate=_now)

    meeting: Mapped[Meeting] = relationship(back_populates="tasks")
    nudges: Mapped[list[Nudge]] = relationship(back_populates="task", cascade="all, delete-orphan")
    escalations: Mapped[list[Escalation]] = relationship(back_populates="task", cascade="all, delete-orphan")
    outreach_drafts: Mapped[list[OutreachDraft]] = relationship(
        back_populates="task", cascade="all, delete-orphan"
    )


class Nudge(Base):
    __tablename__ = "nudges"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    task_id: Mapped[int] = mapped_column(ForeignKey("tasks.id"))
    sent_at: Mapped[datetime] = mapped_column(DateTime, default=_now)
    channel: Mapped[str] = mapped_column(String(40), default="email")
    message: Mapped[str] = mapped_column(Text, default="")
    skipped_reason: Mapped[str] = mapped_column(String(120), default="")

    task: Mapped[Task] = relationship(back_populates="nudges")


class Escalation(Base):
    __tablename__ = "escalations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    task_id: Mapped[int] = mapped_column(ForeignKey("tasks.id"))
    reason: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now)
    resolved: Mapped[bool] = mapped_column(Boolean, default=False)

    task: Mapped[Task] = relationship(back_populates="escalations")


class OutreachDraft(Base):
    __tablename__ = "outreach_drafts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    task_id: Mapped[int] = mapped_column(ForeignKey("tasks.id"))
    contact_name: Mapped[str] = mapped_column(String(120))
    contact_email: Mapped[str] = mapped_column(String(200))
    channel: Mapped[str] = mapped_column(String(40), default="gmail")  # gmail|linkedin|instagram
    contact_handle: Mapped[str] = mapped_column(String(200), default="")
    subject: Mapped[str] = mapped_column(String(300))
    body: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(40), default="draft")  # draft|approved|sent|replied|rejected
    reply_snippet: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now)

    task: Mapped[Task] = relationship(back_populates="outreach_drafts")


class AuditEvent(Base):
    __tablename__ = "audit_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    meeting_id: Mapped[int | None] = mapped_column(ForeignKey("meetings.id"), nullable=True)
    correlation_id: Mapped[str] = mapped_column(String(64), index=True)
    event_type: Mapped[str] = mapped_column(String(80))
    detail: Mapped[str] = mapped_column(Text, default="")
    success: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now)

    meeting: Mapped[Meeting | None] = relationship(back_populates="audit_events")


class AppSetting(Base):
    __tablename__ = "app_settings"

    key: Mapped[str] = mapped_column(String(80), primary_key=True)
    value: Mapped[str] = mapped_column(Text, default="")


class ChatMessage(Base):
    """In-app FollowThrough chat: assignment posts + 1:1 texts."""

    __tablename__ = "chat_messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    meeting_id: Mapped[int] = mapped_column(ForeignKey("meetings.id"), index=True)
    kind: Mapped[str] = mapped_column(String(40), default="system")  # system|assign|dm|outreach
    from_name: Mapped[str] = mapped_column(String(120), default="FollowThrough")
    to_name: Mapped[str] = mapped_column(String(120), default="")
    to_email: Mapped[str] = mapped_column(String(200), default="")
    body: Mapped[str] = mapped_column(Text, default="")
    task_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now)