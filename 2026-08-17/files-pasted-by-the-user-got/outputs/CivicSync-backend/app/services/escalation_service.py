from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.complaint import Complaint, StatusHistory
from app.models.escalation import Escalation
from app.models.enums import ComplaintStatus, EscalationStatus
from app.services.priority_service import OPEN_STATUSES


def run_deadline_monitor(db: Session) -> list[Escalation]:
    """Idempotently flag expired unresolved cases for supervisor review."""
    now = datetime.now(timezone.utc)
    complaints = db.scalars(
        select(Complaint).where(
            Complaint.deadline.is_not(None),
            Complaint.deadline < now,
            Complaint.current_status.in_(OPEN_STATUSES),
        )
    ).all()
    created: list[Escalation] = []
    for complaint in complaints:
        existing = db.scalar(
            select(Escalation).where(
                Escalation.complaint_id == complaint.id,
                Escalation.status.in_([EscalationStatus.TRIGGERED, EscalationStatus.UNDER_REVIEW]),
            )
        )
        if existing:
            continue
        days_overdue = max(1, (now - complaint.deadline).days)
        escalation = Escalation(
            complaint_id=complaint.id,
            escalation_level=len(complaint.escalations) + 1,
            reason="Resolution deadline passed without a recorded resolution. Supervisor review required.",
            days_overdue=days_overdue,
        )
        complaint.current_status = ComplaintStatus.ESCALATED
        db.add(escalation)
        db.add(StatusHistory(complaint_id=complaint.id, status=ComplaintStatus.OVERDUE, note="Deadline missed. Case requires supervisory review."))
        db.add(StatusHistory(complaint_id=complaint.id, status=ComplaintStatus.ESCALATED, note="Automatic escalation triggered for supervisory review."))
        created.append(escalation)
    if created:
        db.commit()
    return created
