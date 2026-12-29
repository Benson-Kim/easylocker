from datetime import datetime
from uuid import UUID

from sqlalchemy import ForeignKey, Index, LargeBinary, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.features.buyers.domain.visit import Standing
from app.shared.database import Base, Identified, Updated, one_of
from app.shared.tenancy import Guarded


class BuyerVisitRow(Identified, Guarded, Updated, Base):
    """No organisation owns it, and the parcel's seller never sees who looked."""

    __tablename__ = "buyer_visit"
    __table_args__ = (
        UniqueConstraint("token_hash"),
        one_of("standing", *(standing.value for standing in Standing), name="standing"),
        Index(None, "parcel_id"),
        Index(None, "expires_at"),
    )

    parcel_id: Mapped[UUID] = mapped_column(ForeignKey("parcel.id"))
    token_hash: Mapped[bytes] = mapped_column(LargeBinary)
    phone_mark: Mapped[bytes] = mapped_column(LargeBinary)
    standing: Mapped[str] = mapped_column(Text)
    expires_at: Mapped[datetime]


class BuyerParcelRow(Identified, Guarded, Updated, Base):
    """What the recipient of a parcel did about it, from whichever browser."""

    __tablename__ = "buyer_parcel"
    __table_args__ = (UniqueConstraint("parcel_id"),)

    parcel_id: Mapped[UUID] = mapped_column(ForeignKey("parcel.id"))
    accepted_at: Mapped[datetime | None]
    code_asked_at: Mapped[datetime | None]


class BuyerLinkRow(Identified, Guarded, Updated, Base):
    """opened_by is the visit that pressed it first. It may have been deleted since."""

    __tablename__ = "buyer_link"
    __table_args__ = (
        UniqueConstraint("token_hash"),
        Index(None, "parcel_id"),
        Index(None, "expires_at"),
    )

    parcel_id: Mapped[UUID] = mapped_column(ForeignKey("parcel.id"))
    token_hash: Mapped[bytes] = mapped_column(LargeBinary)
    phone_mark: Mapped[bytes] = mapped_column(LargeBinary)
    expires_at: Mapped[datetime]
    opened_by: Mapped[UUID | None]
