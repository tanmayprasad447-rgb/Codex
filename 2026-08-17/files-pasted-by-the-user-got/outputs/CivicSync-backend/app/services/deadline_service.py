from datetime import datetime, timedelta, timezone

from app.models.complaint import Complaint
from app.models.enums import ComplaintCategory, PriorityLevel

DEFAULT_DEADLINE_HOURS = {PriorityLevel.HIGH: 48, PriorityLevel.MEDIUM: 120, PriorityLevel.LOW: 240}
EMERGENCY_CATEGORY_HOURS = {ComplaintCategory.SEWAGE: 36, ComplaintCategory.DRAINAGE: 48, ComplaintCategory.WATER: 48}


def deadline_hours(complaint: Complaint) -> int:
    base = DEFAULT_DEADLINE_HOURS[complaint.priority_level]
    if complaint.priority_level == PriorityLevel.HIGH:
        return min(base, EMERGENCY_CATEGORY_HOURS.get(complaint.category, base))
    return base


def generate_deadline(complaint: Complaint, assigned_at: datetime | None = None) -> datetime:
    assigned_at = assigned_at or datetime.now(timezone.utc)
    return assigned_at + timedelta(hours=deadline_hours(complaint))
