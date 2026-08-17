from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.dependencies import get_current_user, require_roles
from app.models.complaint import Complaint, StatusHistory
from app.models.enums import ComplaintStatus, UserRole
from app.models.user import User
from app.schemas.complaint import ComplaintCreate, ComplaintRead, PriorityResponse, StatusUpdate
from app.services.assignment_service import department_name_for
from app.services.priority_service import apply_priority

router = APIRouter(prefix="/complaints", tags=["complaints"])


def generate_reference() -> str:
    return f"CS-{datetime.now(timezone.utc).year}-{datetime.now(timezone.utc).strftime('%f')[-6:]}"


def complaint_query():
    return select(Complaint).options(selectinload(Complaint.status_history), selectinload(Complaint.assignment))


def get_complaint_or_404(db: Session, reference: str) -> Complaint:
    complaint = db.scalar(complaint_query().where(Complaint.reference == reference.upper()))
    if not complaint:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found")
    return complaint


def ensure_access(complaint: Complaint, user: User) -> None:
    if user.role == UserRole.CITIZEN and complaint.citizen_id != user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You can only access your own reports")


@router.post("", response_model=ComplaintRead, status_code=status.HTTP_201_CREATED)
def create_complaint(payload: ComplaintCreate, db: Session = Depends(get_db), user: User = Depends(require_roles(UserRole.CITIZEN))) -> Complaint:
    complaint = Complaint(
        reference=generate_reference(),
        citizen_id=user.id,
        category=payload.category,
        severity=payload.severity,
        description=payload.description,
        area=payload.area.strip(),
        ward=payload.ward.strip(),
        latitude=payload.latitude,
        longitude=payload.longitude,
        affected_households=payload.affected_households,
        evidence=[item.model_dump() for item in payload.evidence],
        current_status=ComplaintStatus.SUBMITTED,
        suggested_department=department_name_for(payload.category),
    )
    db.add(complaint)
    db.flush()
    apply_priority(db, complaint)
    complaint.current_status = ComplaintStatus.ANALYZED
    db.add(StatusHistory(complaint_id=complaint.id, status=ComplaintStatus.SUBMITTED, note="Citizen report received.", actor_user_id=user.id))
    db.add(StatusHistory(complaint_id=complaint.id, status=ComplaintStatus.ANALYZED, note="Transparent priority recommendation generated; assignment awaits human review.", actor_user_id=user.id))
    db.commit()
    return get_complaint_or_404(db, complaint.reference)


@router.get("", response_model=list[ComplaintRead])
def list_complaints(
    status_filter: ComplaintStatus | None = Query(default=None, alias="status"),
    ward: str | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[Complaint]:
    query = complaint_query().order_by(Complaint.submitted_at.desc())
    if user.role == UserRole.CITIZEN:
        query = query.where(Complaint.citizen_id == user.id)
    if status_filter:
        query = query.where(Complaint.current_status == status_filter)
    if ward:
        query = query.where(Complaint.ward == ward)
    return list(db.scalars(query).unique().all())


@router.get("/{reference}", response_model=ComplaintRead)
def read_complaint(reference: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> Complaint:
    complaint = get_complaint_or_404(db, reference)
    ensure_access(complaint, user)
    return complaint


@router.post("/{reference}/analyze", response_model=PriorityResponse)
def analyze_complaint(reference: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> PriorityResponse:
    complaint = get_complaint_or_404(db, reference)
    ensure_access(complaint, user)
    apply_priority(db, complaint)
    db.commit()
    return PriorityResponse(complaint_reference=complaint.reference, score=complaint.priority_score, level=complaint.priority_level, reasons=complaint.score_explanation)


@router.put("/{reference}/status", response_model=ComplaintRead)
def update_status(
    reference: str,
    payload: StatusUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.OFFICIAL, UserRole.SUPERVISOR, UserRole.ADMIN)),
) -> Complaint:
    complaint = get_complaint_or_404(db, reference)
    if user.role == UserRole.OFFICIAL and (not complaint.assignment or complaint.assignment.official.user_id != user.id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="This complaint is not assigned to you")
    complaint.current_status = payload.status
    if payload.status in {ComplaintStatus.RESOLVED, ComplaintStatus.CLOSED}:
        complaint.resolved_at = datetime.now(timezone.utc)
    db.add(StatusHistory(complaint_id=complaint.id, status=payload.status, note=payload.note, actor_user_id=user.id))
    db.commit()
    return get_complaint_or_404(db, complaint.reference)


@router.get("/{reference}/priority", response_model=PriorityResponse)
def priority(reference: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> PriorityResponse:
    complaint = get_complaint_or_404(db, reference)
    ensure_access(complaint, user)
    return PriorityResponse(complaint_reference=complaint.reference, score=complaint.priority_score, level=complaint.priority_level, reasons=complaint.score_explanation)
