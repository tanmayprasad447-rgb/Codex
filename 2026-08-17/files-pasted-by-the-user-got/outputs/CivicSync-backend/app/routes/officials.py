from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.dependencies import require_roles
from app.models.assignment import Assignment
from app.models.complaint import Complaint
from app.models.enums import ComplaintStatus, UserRole
from app.models.user import Official, User
from app.schemas.official import OfficialRead

router = APIRouter(prefix="/officials", tags=["officials"])


@router.get("", response_model=list[OfficialRead])
def list_officials(
    ward: str | None = None,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.OFFICIAL, UserRole.SUPERVISOR, UserRole.ADMIN)),
) -> list[OfficialRead]:
    query = select(Official).options(joinedload(Official.user), joinedload(Official.department)).order_by(Official.id)
    if ward:
        query = query.where(Official.ward == ward)
    officials = db.scalars(query).all()
    rows = []
    for official in officials:
        active_assignments = db.scalar(
            select(func.count(Assignment.id)).join(Complaint).where(
                Assignment.official_id == official.id,
                Complaint.current_status.not_in([ComplaintStatus.RESOLVED, ComplaintStatus.CLOSED]),
            )
        ) or 0
        rows.append(OfficialRead(
            id=official.id,
            official_reference=official.official_reference,
            designation=official.designation,
            ward=official.ward,
            specialization=official.specialization,
            is_available=official.is_available,
            name=official.user.name,
            department=official.department.name,
            active_assignments=active_assignments,
        ))
    return rows
