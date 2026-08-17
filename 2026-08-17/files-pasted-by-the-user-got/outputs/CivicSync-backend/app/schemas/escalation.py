from datetime import datetime

from pydantic import BaseModel, Field

from app.models.enums import EscalationStatus


class EscalationRead(BaseModel):
    id: int
    complaint_reference: str
    escalation_level: int
    status: EscalationStatus
    reason: str
    days_overdue: int
    triggered_at: datetime
    review_note: str | None


class EscalationReview(BaseModel):
    status: EscalationStatus
    review_note: str = Field(min_length=3, max_length=1000)
