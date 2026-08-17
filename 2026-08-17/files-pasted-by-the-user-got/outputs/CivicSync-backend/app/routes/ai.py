from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models.complaint import Complaint
from app.models.enums import ComplaintCategory, ComplaintStatus, PriorityLevel
from app.models.user import User
from app.schemas.ai import AreaAnalysisResponse
from app.services.priority_service import OPEN_STATUSES

router = APIRouter(prefix="/ai", tags=["transparent civic analysis"])


@router.get("/analyze-area", response_model=AreaAnalysisResponse)
def analyze_area(
    ward: str = Query(min_length=1, max_length=40),
    category: ComplaintCategory = Query(),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> AreaAnalysisResponse:
    reports = db.scalar(select(func.count(Complaint.id)).where(Complaint.ward == ward, Complaint.category == category)) or 0
    unresolved = db.scalar(select(func.count(Complaint.id)).where(Complaint.ward == ward, Complaint.category == category, Complaint.current_status.in_(OPEN_STATUSES))) or 0
    overdue = db.scalar(select(func.count(Complaint.id)).where(Complaint.ward == ward, Complaint.category == category, Complaint.current_status.in_([ComplaintStatus.OVERDUE, ComplaintStatus.ESCALATED]))) or 0
    score = min(100, reports * 4 + unresolved * 7 + overdue * 10)
    priority = PriorityLevel.HIGH if score >= 75 else PriorityLevel.MEDIUM if score >= 45 else PriorityLevel.LOW
    reasons = [f"{reports} report(s) in Ward {ward} for {category.value.replace('_', ' ')}", f"{unresolved} unresolved report(s)"]
    if overdue:
        reasons.append(f"{overdue} overdue or escalated report(s)")
    else:
        reasons.append("No verified planned-work data has been connected")
    return AreaAnalysisResponse(
        ward=ward,
        category=category,
        report_count=reports,
        unresolved_count=unresolved,
        overdue_count=overdue,
        priority_score=score,
        priority=priority,
        reasons=reasons,
        recommendation="Conduct a local inspection and review the linked reports before deciding on an intervention." if priority != PriorityLevel.LOW else "Monitor reports and add verified work-order data when available.",
        data_status="citizen reports and seeded demo directory only; no live government work-order or GIS integration",
    )
