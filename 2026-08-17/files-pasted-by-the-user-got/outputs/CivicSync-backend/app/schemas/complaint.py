from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.enums import ComplaintCategory, ComplaintStatus, PriorityLevel, Severity


class EvidenceItem(BaseModel):
    name: str = Field(min_length=1, max_length=180)
    url: str = Field(min_length=1, max_length=500)
    mime_type: str = Field(min_length=3, max_length=80)


class ComplaintCreate(BaseModel):
    category: ComplaintCategory
    severity: Severity
    description: str = Field(min_length=12, max_length=4000)
    area: str = Field(min_length=2, max_length=160)
    ward: str = Field(min_length=1, max_length=40)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    affected_households: int = Field(default=0, ge=0, le=100000)
    evidence: list[EvidenceItem] = Field(default_factory=list, max_length=5)

    @field_validator("description")
    @classmethod
    def trim_description(cls, value: str) -> str:
        return value.strip()


class StatusUpdate(BaseModel):
    status: ComplaintStatus
    note: str = Field(min_length=3, max_length=1000)


class StatusHistoryRead(BaseModel):
    status: ComplaintStatus
    note: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ComplaintRead(BaseModel):
    id: int
    reference: str
    category: ComplaintCategory
    severity: Severity
    description: str
    area: str
    ward: str
    latitude: float | None
    longitude: float | None
    affected_households: int
    priority_score: int
    priority_level: PriorityLevel
    score_explanation: list[dict[str, Any]]
    suggested_department: str | None
    current_status: ComplaintStatus
    submitted_at: datetime
    assigned_at: datetime | None
    deadline: datetime | None
    resolved_at: datetime | None
    status_history: list[StatusHistoryRead] = []

    model_config = ConfigDict(from_attributes=True)


class PriorityResponse(BaseModel):
    complaint_reference: str
    score: int
    level: PriorityLevel
    reasons: list[dict[str, Any]]
    method: str = "transparent_rule_based_v1"
    disclaimer: str = "Recommendation for human review; not a trained AI model or automatic decision."
