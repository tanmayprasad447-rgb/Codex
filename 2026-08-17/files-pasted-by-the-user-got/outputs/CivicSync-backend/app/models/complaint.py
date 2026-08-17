from datetime import datetime, timezone
from typing import Any

from sqlalchemy import DateTime, Enum, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.enums import ComplaintCategory, ComplaintStatus, PriorityLevel, Severity


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Complaint(Base):
    __tablename__ = "complaints"

    id: Mapped[int] = mapped_column(primary_key=True)
    reference: Mapped[str] = mapped_column(String(30), unique=True, index=True)
    citizen_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    category: Mapped[ComplaintCategory] = mapped_column(Enum(ComplaintCategory), index=True)
    severity: Mapped[Severity] = mapped_column(Enum(Severity))
    description: Mapped[str] = mapped_column(Text)
    area: Mapped[str] = mapped_column(String(160), index=True)
    ward: Mapped[str] = mapped_column(String(40), index=True)
    latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    affected_households: Mapped[int] = mapped_column(Integer, default=0)
    evidence: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    priority_score: Mapped[int] = mapped_column(Integer, default=0)
    priority_level: Mapped[PriorityLevel] = mapped_column(Enum(PriorityLevel), default=PriorityLevel.LOW)
    score_explanation: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    suggested_department: Mapped[str | None] = mapped_column(String(120), nullable=True)
    data_source: Mapped[str] = mapped_column(String(30), default="citizen_report")
    current_status: Mapped[ComplaintStatus] = mapped_column(Enum(ComplaintStatus), default=ComplaintStatus.SUBMITTED, index=True)
    submitted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    assigned_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    deadline: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    citizen: Mapped["User"] = relationship(back_populates="complaints", foreign_keys=[citizen_id])
    assignment: Mapped["Assignment | None"] = relationship(back_populates="complaint", uselist=False, cascade="all, delete-orphan")
    status_history: Mapped[list["StatusHistory"]] = relationship(back_populates="complaint", cascade="all, delete-orphan", order_by="StatusHistory.created_at")
    escalations: Mapped[list["Escalation"]] = relationship(back_populates="complaint", cascade="all, delete-orphan")


class StatusHistory(Base):
    __tablename__ = "status_history"

    id: Mapped[int] = mapped_column(primary_key=True)
    complaint_id: Mapped[int] = mapped_column(ForeignKey("complaints.id"), index=True)
    status: Mapped[ComplaintStatus] = mapped_column(Enum(ComplaintStatus))
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    actor_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    complaint: Mapped[Complaint] = relationship(back_populates="status_history")
