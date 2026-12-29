from datetime import datetime
from typing import Any

from sqlalchemy import Index, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.shared.database import Base, Identified, Updated, one_of
from app.shared.tenancy import Guarded


class MenuSessionRow(Identified, Guarded, Updated, Base):
    """Deleted after some days. What people type is digits of a menu and never a code."""

    __tablename__ = "ussd_session"
    __table_args__ = (
        UniqueConstraint("provider", "reference"),
        one_of("language", "en", "sw", name="language"),
        Index(None, "created_at"),
    )

    provider: Mapped[str] = mapped_column(Text)
    reference: Mapped[str] = mapped_column(Text)
    phone: Mapped[str] = mapped_column(Text)
    language: Mapped[str] = mapped_column(Text)
    place: Mapped[str | None] = mapped_column(Text)
    facts: Mapped[dict[str, Any]] = mapped_column(JSONB)
    heard: Mapped[str] = mapped_column(Text)
    answer: Mapped[str | None] = mapped_column(Text)
    committed: Mapped[bool]
    steps: Mapped[int]
    expires_at: Mapped[datetime]
