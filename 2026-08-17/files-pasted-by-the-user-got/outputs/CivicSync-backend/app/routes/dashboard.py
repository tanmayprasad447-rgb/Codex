from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import require_roles
from app.models.complaint import Complaint
from app.models.enums import ComplaintStatus, UserRole
from app.models.escalation import Escalation
from app.models.user import User
from app.schemas.dashboard import DashboardStatistics

router = APIRouter(prefix="/dashboard", tags=["government dashboard"])


@router.get("/statistics", response_model=DashboardStatistics)
def statistics(
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.OFFICIAL, UserRole.SUPERVISOR, UserRole.ADMIN)),
) -> DashboardStatistics:
    total = db.scalar(select(func.count(Complaint.id))) or 0
    pending = db.scalar(select(func.count(Complaint.id)).where(Complaint.current_status.in_([ComplaintStatus.SUBMITTED, ComplaintStatus.ANALYZED, ComplaintStatus.ASSIGNED]))) or 0
    in_progress = db.scalar(select(func.count(Complaint.id)).where(Complaint.current_status.in_([ComplaintStatus.IN_PROGRESS, ComplaintStatus.INSPECTION]))) or 0
    resolved = db.scalar(select(func.count(Complaint.id)).where(Complaint.current_status.in_([ComplaintStatus.RESOLVED, ComplaintStatus.CLOSED]))) or 0
    overdue = db.scalar(select(func.count(Complaint.id)).where(Complaint.current_status.in_([ComplaintStatus.OVERDUE, ComplaintStatus.ESCALATED]))) or 0
    escalated = db.scalar(select(func.count(Escalation.id))) or 0
    completed = db.scalars(select(Complaint).where(Complaint.resolved_at.is_not(None), Complaint.assigned_at.is_not(None))).all()
    resolution_hours = [(case.resolved_at - case.assigned_at).total_seconds() / 3600 for case in completed]
    on_time = [case for case in completed if case.deadline and case.resolved_at <= case.deadline]
    return DashboardStatistics(
        total_complaints=total,
        pending=pending,
        in_progress=in_progress,
        resolved=resolved,
        overdue=overdue,
        escalated=escalated,
        average_resolution_hours=round(sum(resolution_hours) / len(resolution_hours), 2) if resolution_hours else None,
        deadline_success_rate=round((len(on_time) / len(completed)) * 100, 1) if completed else None,
        source_label="demo/seed data and citizen reports; no live government systems connected",
    )
