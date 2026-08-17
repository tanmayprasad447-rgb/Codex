from pydantic import BaseModel, Field

from app.models.enums import ComplaintCategory, PriorityLevel


class AreaAnalysisResponse(BaseModel):
    ward: str
    category: ComplaintCategory
    report_count: int
    unresolved_count: int
    overdue_count: int
    priority_score: int = Field(ge=0, le=100)
    priority: PriorityLevel
    reasons: list[str]
    recommendation: str
    data_status: str
    model: str = "transparent_rule_based_v1"
