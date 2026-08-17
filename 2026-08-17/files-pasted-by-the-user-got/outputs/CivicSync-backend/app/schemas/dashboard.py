from pydantic import BaseModel


class DashboardStatistics(BaseModel):
    total_complaints: int
    pending: int
    in_progress: int
    resolved: int
    overdue: int
    escalated: int
    average_resolution_hours: float | None
    deadline_success_rate: float | None
    source_label: str
