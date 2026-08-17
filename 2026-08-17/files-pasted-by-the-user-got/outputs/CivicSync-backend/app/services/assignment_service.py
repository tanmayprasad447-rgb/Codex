from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.models.assignment import Assignment
from app.models.complaint import Complaint
from app.models.enums import ComplaintCategory, ComplaintStatus
from app.models.user import Department, Official

DEPARTMENT_BY_CATEGORY = {
    ComplaintCategory.WATER: "Water Supply Department",
    ComplaintCategory.SEWAGE: "Sanitation and Sewerage Department",
    ComplaintCategory.DRAINAGE: "Sanitation and Sewerage Department",
    ComplaintCategory.ROAD: "Roads and Works Department",
    ComplaintCategory.STREETLIGHT: "Electrical Services Department",
    ComplaintCategory.GARBAGE: "Solid Waste Management Department",
    ComplaintCategory.TRAFFIC: "Traffic Infrastructure Department",
    ComplaintCategory.SANITATION: "Sanitation and Sewerage Department",
    ComplaintCategory.OTHER: "Civic Coordination Cell",
}


def department_name_for(category: ComplaintCategory) -> str:
    return DEPARTMENT_BY_CATEGORY[category]


def get_assignment_recommendation(db: Session, complaint: Complaint) -> dict:
    department_name = department_name_for(complaint.category)
    department = db.scalar(select(Department).where(Department.name == department_name))
    if not department:
        return {"official": None, "department": department_name, "rationale": "No matching official directory record is available yet."}

    active_count = (
        select(func.count(Assignment.id))
        .where(Assignment.official_id == Official.id)
        .join(Complaint, Assignment.complaint_id == Complaint.id)
        .where(Complaint.current_status.not_in([ComplaintStatus.RESOLVED, ComplaintStatus.CLOSED]))
        .correlate(Official)
        .scalar_subquery()
    )
    candidates = db.scalars(
        select(Official)
        .options(joinedload(Official.user), joinedload(Official.department))
        .where(Official.department_id == department.id, Official.is_available.is_(True))
        .order_by((Official.ward == complaint.ward).desc(), (Official.specialization == complaint.category).desc(), active_count.asc(), Official.id.asc())
    ).all()
    if not candidates:
        return {"official": None, "department": department_name, "rationale": "Department matched, but no available official is registered for assignment."}
    official = candidates[0]
    workload = db.scalar(select(func.count(Assignment.id)).where(Assignment.official_id == official.id)) or 0
    match_reasons = ["department responsibility matched"]
    if official.ward == complaint.ward:
        match_reasons.append("ward responsibility matched")
    if official.specialization == complaint.category:
        match_reasons.append("specialization matched")
    match_reasons.append(f"current recorded assignments: {workload}")
    return {"official": official, "department": department_name, "rationale": "; ".join(match_reasons), "active_assignments": workload}
