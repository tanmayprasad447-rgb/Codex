from enum import Enum


class StrEnum(str, Enum):
    pass


class UserRole(StrEnum):
    CITIZEN = "citizen"
    OFFICIAL = "official"
    SUPERVISOR = "supervisor"
    ADMIN = "admin"


class ComplaintCategory(StrEnum):
    WATER = "water"
    SEWAGE = "sewage"
    DRAINAGE = "drainage"
    ROAD = "road"
    STREETLIGHT = "streetlight"
    GARBAGE = "garbage"
    TRAFFIC = "traffic"
    SANITATION = "sanitation"
    OTHER = "other"


class Severity(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class PriorityLevel(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class ComplaintStatus(StrEnum):
    SUBMITTED = "submitted"
    ANALYZED = "analyzed"
    ASSIGNED = "assigned"
    IN_PROGRESS = "in_progress"
    INSPECTION = "inspection"
    RESOLVED = "resolved"
    OVERDUE = "overdue"
    ESCALATED = "escalated"
    CLOSED = "closed"


class EscalationStatus(StrEnum):
    TRIGGERED = "triggered"
    UNDER_REVIEW = "under_review"
    RESOLVED = "resolved"
