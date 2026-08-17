from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.enums import ComplaintCategory, UserRole


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[UserRole] = mapped_column(Enum(UserRole), default=UserRole.CITIZEN, index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    complaints: Mapped[list["Complaint"]] = relationship(back_populates="citizen", foreign_keys="Complaint.citizen_id")
    official_profile: Mapped["Official | None"] = relationship(back_populates="user", uselist=False)


class Department(Base):
    __tablename__ = "departments"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True)
    code: Mapped[str] = mapped_column(String(30), unique=True)
    contact_reference: Mapped[str | None] = mapped_column(String(120), nullable=True)

    officials: Mapped[list["Official"]] = relationship(back_populates="department")


class Official(Base):
    __tablename__ = "officials"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), unique=True)
    department_id: Mapped[int] = mapped_column(ForeignKey("departments.id"))
    official_reference: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    designation: Mapped[str] = mapped_column(String(120))
    ward: Mapped[str | None] = mapped_column(String(40), nullable=True, index=True)
    specialization: Mapped[ComplaintCategory | None] = mapped_column(Enum(ComplaintCategory), nullable=True)
    is_available: Mapped[bool] = mapped_column(Boolean, default=True)

    user: Mapped[User] = relationship(back_populates="official_profile")
    department: Mapped[Department] = relationship(back_populates="officials")
    assignments: Mapped[list["Assignment"]] = relationship(back_populates="official")
