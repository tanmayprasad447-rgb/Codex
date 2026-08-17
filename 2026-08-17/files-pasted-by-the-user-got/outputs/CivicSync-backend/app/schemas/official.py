from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import ComplaintCategory


class OfficialRead(BaseModel):
    id: int
    official_reference: str
    designation: str
    ward: str | None
    specialization: ComplaintCategory | None
    is_available: bool
    name: str
    department: str
    active_assignments: int = 0


class AssignmentCreate(BaseModel):
    complaint_reference: str
    official_id: int | None = None
    rationale: str | None = Field(default=None, max_length=500)


class AssignmentRead(BaseModel):
    id: int
    complaint_reference: str
    official_id: int
    official_name: str
    assigned_at: str
    rationale: str


class RecommendationRead(BaseModel):
    official_id: int | None
    official_name: str | None
    department: str
    rationale: str
    active_assignments: int | None
