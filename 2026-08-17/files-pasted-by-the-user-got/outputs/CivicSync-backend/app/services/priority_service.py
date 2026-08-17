from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.complaint import Complaint
from app.models.enums import ComplaintStatus, PriorityLevel, Severity

CATEGORY_BASE_WEIGHT = {
    "water": 9,
    "sewage": 11,
    "drainage": 10,
    "road": 7,
    "streetlight": 5,
    "garbage": 7,
    "traffic": 8,
    "sanitation": 9,
    "other": 4,
}
SEVERITY_WEIGHT = {Severity.LOW: 8, Severity.MEDIUM: 18, Severity.HIGH: 30}
OPEN_STATUSES = (ComplaintStatus.SUBMITTED, ComplaintStatus.ANALYZED, ComplaintStatus.ASSIGNED, ComplaintStatus.IN_PROGRESS, ComplaintStatus.INSPECTION, ComplaintStatus.OVERDUE, ComplaintStatus.ESCALATED)


def _reason(label: str, points: int, detail: str) -> dict[str, int | str]:
    return {"factor": label, "points": points, "detail": detail}


def calculate_priority(db: Session, complaint: Complaint) -> tuple[int, PriorityLevel, list[dict[str, int | str]]]:
    """Return transparent scoring components. This is deliberately not a trained model."""
    reasons: list[dict[str, int | str]] = []
    score = CATEGORY_BASE_WEIGHT[complaint.category.value]
    reasons.append(_reason("infrastructure category", score, f"{complaint.category.value.replace('_', ' ').title()} urgency baseline"))

    severity_points = SEVERITY_WEIGHT[complaint.severity]
    score += severity_points
    reasons.append(_reason("reported severity", severity_points, f"Citizen marked the issue as {complaint.severity.value}"))

    similar_count = db.scalar(
        select(func.count(Complaint.id)).where(
            Complaint.id != complaint.id,
            Complaint.ward == complaint.ward,
            Complaint.category == complaint.category,
            Complaint.current_status.in_(OPEN_STATUSES),
        )
    ) or 0
    if similar_count:
        concentration_points = min(20, similar_count * 3)
        score += concentration_points
        reasons.append(_reason("geographical concentration", concentration_points, f"{similar_count} other open {complaint.category.value} reports in Ward {complaint.ward}"))

    if complaint.affected_households:
        household_points = min(15, 3 + complaint.affected_households // 8)
        score += household_points
        reasons.append(_reason("potential impact", household_points, f"Reporter indicated approximately {complaint.affected_households} affected households"))

    now = datetime.now(timezone.utc)
    age_days = max(0, (now - complaint.submitted_at).days)
    if age_days:
        age_points = min(10, age_days)
        score += age_points
        reasons.append(_reason("report age", age_points, f"Report has remained open for {age_days} day(s)"))

    unresolved_historic = db.scalar(
        select(func.count(Complaint.id)).where(
            Complaint.id != complaint.id,
            Complaint.ward == complaint.ward,
            Complaint.category == complaint.category,
            Complaint.current_status.in_([ComplaintStatus.OVERDUE, ComplaintStatus.ESCALATED]),
        )
    ) or 0
    if unresolved_historic:
        history_points = min(12, unresolved_historic * 4)
        score += history_points
        reasons.append(_reason("previous unresolved work", history_points, f"{unresolved_historic} similar report(s) are overdue or escalated"))

    score = min(100, score)
    level = PriorityLevel.HIGH if score >= 75 else PriorityLevel.MEDIUM if score >= 45 else PriorityLevel.LOW
    return score, level, reasons


def apply_priority(db: Session, complaint: Complaint) -> Complaint:
    score, level, reasons = calculate_priority(db, complaint)
    complaint.priority_score = score
    complaint.priority_level = level
    complaint.score_explanation = reasons
    return complaint
