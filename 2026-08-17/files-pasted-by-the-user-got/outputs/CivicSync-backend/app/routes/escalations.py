from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.dependencies import require_roles
from app.models.escalation import Escalation
from app.models.enums import EscalationStatus, UserRole
from app.models.user import User
from app.schemas.escalation import EscalationRead, EscalationReview
from app.services.escalation_service import run_deadline_monitor

router = APIRouter(prefix="/escalations", tags=["escalations"])


def read_escalation(item: Escalation) -> EscalationRead:
    return EscalationRead(
        id=item.id,
        complaint_reference=item.complaint.reference,
        escalation_level=item.escalation_level,
        status=item.status,
        reason=item.reason,
        days_overdue=item.days_overdue,
        triggered_at=item.triggered_at,
        review_note=item.review_note,
    )


@router.get("", response_model=list[EscalationRead])
def list_escalations(
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.SUPERVISOR, UserRole.ADMIN)),
) -> list[EscalationRead]:
    items = db.scalars(select(Escalation).options(joinedload(Escalation.complaint)).order_by(Escalation.triggered_at.desc())).all()
    return [read_escalation(item) for item in items]


@router.post("/{escalation_id}/review", response_model=EscalationRead)
def review_escalation(
    escalation_id: int,
    payload: EscalationReview,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.SUPERVISOR, UserRole.ADMIN)),
) -> EscalationRead:
    item = db.scalar(select(Escalation).options(joinedload(Escalation.complaint)).where(Escalation.id == escalation_id))
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Escalation not found")
    item.status = payload.status
    item.review_note = payload.review_note
    item.reviewed_by_id = user.id
    item.reviewed_at = datetime.now(timezone.utc)
    db.commit()
    return read_escalation(item)


@router.post("/monitor/run", response_model=list[EscalationRead])
def monitor_deadlines(
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.ADMIN)),
) -> list[EscalationRead]:
    created = run_deadline_monitor(db)
    for item in created:
        db.refresh(item)
        db.refresh(item.complaint)
    return [read_escalation(item) for item in created]
