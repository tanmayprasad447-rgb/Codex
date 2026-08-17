"""Demo-only directory and reports. Never label these as live government data."""
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.assignment import Assignment
from app.models.complaint import Complaint, StatusHistory
from app.models.enums import ComplaintCategory, ComplaintStatus, PriorityLevel, Severity, UserRole
from app.models.user import Department, Official, User
from app.services.assignment_service import department_name_for
from app.services.deadline_service import generate_deadline
from app.services.priority_service import apply_priority

DEPARTMENTS = [
    ("Water Supply Department", "WATER"),
    ("Sanitation and Sewerage Department", "SAN"),
    ("Roads and Works Department", "ROADS"),
    ("Electrical Services Department", "ELEC"),
    ("Solid Waste Management Department", "SWM"),
    ("Traffic Infrastructure Department", "TRAFFIC"),
    ("Civic Coordination Cell", "CIVIC"),
]


def seed_demo_data(db: Session) -> None:
    if db.scalar(select(User.id).limit(1)):
        return
    password = hash_password("CivicSync!2026")
    citizen = User(name="Demo Citizen", email="citizen@civicsync.demo", password_hash=password, role=UserRole.CITIZEN)
    supervisor = User(name="Aditi Deshmukh", email="supervisor@civicsync.demo", password_hash=password, role=UserRole.SUPERVISOR)
    admin = User(name="CivicSync Admin", email="admin@civicsync.demo", password_hash=password, role=UserRole.ADMIN)
    water_user = User(name="Rohan Kale", email="water.official@civicsync.demo", password_hash=password, role=UserRole.OFFICIAL)
    sanitation_user = User(name="Meera Joshi", email="sanitation.official@civicsync.demo", password_hash=password, role=UserRole.OFFICIAL)
    db.add_all([citizen, supervisor, admin, water_user, sanitation_user])
    db.flush()

    departments = {name: Department(name=name, code=code, contact_reference=f"{code}-DESK") for name, code in DEPARTMENTS}
    db.add_all(departments.values())
    db.flush()
    water_official = Official(user_id=water_user.id, department_id=departments["Water Supply Department"].id, official_reference="NMC-WTR-016", designation="Ward Water Inspector", ward="16", specialization=ComplaintCategory.WATER)
    sanitation_official = Official(user_id=sanitation_user.id, department_id=departments["Sanitation and Sewerage Department"].id, official_reference="NMC-SAN-012", designation="Sanitation Inspector", ward="12", specialization=ComplaintCategory.DRAINAGE)
    db.add_all([water_official, sanitation_official])
    db.flush()

    now = datetime.now(timezone.utc)
    water_case = Complaint(
        reference="CS-2026-000231",
        citizen_id=citizen.id,
        category=ComplaintCategory.WATER,
        severity=Severity.HIGH,
        description="Water pipeline leakage near the public park, affecting the surrounding homes.",
        area="Dharampeth",
        ward="16",
        affected_households=32,
        suggested_department=department_name_for(ComplaintCategory.WATER),
        current_status=ComplaintStatus.IN_PROGRESS,
        submitted_at=now - timedelta(days=2),
        assigned_at=now - timedelta(days=1),
        data_source="demo_seed",
    )
    db.add(water_case)
    db.flush()
    apply_priority(db, water_case)
    water_case.deadline = generate_deadline(water_case, water_case.assigned_at)
    water_assignment = Assignment(complaint_id=water_case.id, official_id=water_official.id, assigned_by_id=supervisor.id, rationale="department responsibility matched; ward responsibility matched; specialization matched; current recorded assignments: 0", assigned_at=water_case.assigned_at)
    db.add(water_assignment)
    db.add_all([
        StatusHistory(complaint_id=water_case.id, status=ComplaintStatus.SUBMITTED, note="Demo citizen report received.", actor_user_id=citizen.id, created_at=water_case.submitted_at),
        StatusHistory(complaint_id=water_case.id, status=ComplaintStatus.ANALYZED, note="Transparent priority recommendation generated.", actor_user_id=supervisor.id, created_at=water_case.submitted_at + timedelta(minutes=1)),
        StatusHistory(complaint_id=water_case.id, status=ComplaintStatus.ASSIGNED, note="Assigned for inspection.", actor_user_id=supervisor.id, created_at=water_case.assigned_at),
        StatusHistory(complaint_id=water_case.id, status=ComplaintStatus.IN_PROGRESS, note="Site inspection scheduled.", actor_user_id=water_user.id, created_at=now - timedelta(hours=5)),
    ])

    drainage_case = Complaint(
        reference="CS-2026-000224",
        citizen_id=citizen.id,
        category=ComplaintCategory.DRAINAGE,
        severity=Severity.MEDIUM,
        description="Drain blockage after heavy rain near the ward market entrance.",
        area="Ward 12 market",
        ward="12",
        affected_households=14,
        suggested_department=department_name_for(ComplaintCategory.DRAINAGE),
        current_status=ComplaintStatus.ANALYZED,
        submitted_at=now - timedelta(days=4),
        data_source="demo_seed",
    )
    db.add(drainage_case)
    db.flush()
    apply_priority(db, drainage_case)
    db.add_all([
        StatusHistory(complaint_id=drainage_case.id, status=ComplaintStatus.SUBMITTED, note="Demo citizen report received.", actor_user_id=citizen.id, created_at=drainage_case.submitted_at),
        StatusHistory(complaint_id=drainage_case.id, status=ComplaintStatus.ANALYZED, note="Awaiting supervisor assignment review.", actor_user_id=supervisor.id, created_at=drainage_case.submitted_at + timedelta(minutes=1)),
    ])
    db.commit()
