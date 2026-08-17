from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.dependencies import require_roles
from app.models.assignment import Assignment
from app.models.complaint import Complaint, StatusHistory
from app.models.enums import ComplaintStatus, UserRole
from app.models.user import Official, User
from app.routes.complaints import get_complaint_or_404
from app.schemas.official import AssignmentCreate, AssignmentRead, RecommendationRead
from app.services.assignment_service import get_assignment_recommendation
from app.services.deadline_service import generate_deadline

router = APIRouter(prefix="/assignments", tags=["assignments"])


def assignment_read(assignment: Assignment) -> AssignmentRead:
    return AssignmentRead(
        id=assignment.id,
        complaint_reference=assignment.complaint.reference,
        official_id=assignment.official_id,
        official_name=assignment.official.user.name,
        assigned_at=assignment.assigned_at.isoformat(),
        rationale=assignment.rationale,
    )


@router.get("/recommendation/{reference}", response_model=RecommendationRead)
def recommendation(
    reference: str,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.OFFICIAL, UserRole.SUPERVISOR, UserRole.ADMIN)),
) -> RecommendationRead:
    complaint = get_complaint_or_404(db, reference)
    result = get_assignment_recommendation(db, complaint)
    official = result.get("official")
    return RecommendationRead(
        official_id=official.id if official else None,
        official_name=official.user.name if official else None,
        department=result["department"],
        rationale=result["rationale"],
        active_assignments=result.get("active_assignments"),
    )


@router.post("", response_model=AssignmentRead, status_code=status.HTTP_201_CREATED)
def create_assignment(
    payload: AssignmentCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.SUPERVISOR, UserRole.ADMIN)),
) -> AssignmentRead:
    complaint = get_complaint_or_404(db, payload.complaint_reference)
    if complaint.assignment:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This complaint is already assigned")
    recommendation_result = get_assignment_recommendation(db, complaint)
    official = recommendation_result.get("official")
    if payload.official_id:
        official = db.scalar(select(Official).options(joinedload(Official.user)).where(Official.id == payload.official_id))
        if not official or not official.is_available:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Selected official is not available")
    if not official:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="No suitable official is available; assign after updating the official directory")
    rationale = payload.rationale or recommendation_result["rationale"]
    now = datetime.now(timezone.utc)
    assignment = Assignment(complaint_id=complaint.id, official_id=official.id, assigned_by_id=user.id, rationale=rationale, assigned_at=now)
    complaint.assigned_at = now
    complaint.deadline = generate_deadline(complaint, now)
    complaint.current_status = ComplaintStatus.ASSIGNED
    db.add(assignment)
    db.add(StatusHistory(complaint_id=complaint.id, status=ComplaintStatus.ASSIGNED, note=f"Assigned to {official.user.name}. {rationale}", actor_user_id=user.id))
    db.commit()
    assignment = db.scalar(select(Assignment).options(joinedload(Assignment.complaint), joinedload(Assignment.official).joinedload(Official.user)).where(Assignment.id == assignment.id))
    return assignment_read(assignment)


@router.get("", response_model=list[AssignmentRead])
def list_assignments(
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.OFFICIAL, UserRole.SUPERVISOR, UserRole.ADMIN)),
) -> list[AssignmentRead]:
    assignments = db.scalars(select(Assignment).options(joinedload(Assignment.complaint), joinedload(Assignment.official).joinedload(Official.user)).order_by(Assignment.assigned_at.desc())).all()
    return [assignment_read(item) for item in assignments]
