from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, ForeignKey, Index, LargeBinary, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.features.buyers.domain.phone_check import Wish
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
    phone_checked_until: Mapped[datetime | None]
    expires_at: Mapped[datetime]


class BuyerParcelRow(Identified, Guarded, Updated, Base):
    """What the recipient of a parcel did about it, from whichever browser."""

    __tablename__ = "buyer_parcel"
    __table_args__ = (UniqueConstraint("parcel_id"),)

    parcel_id: Mapped[UUID] = mapped_column(ForeignKey("parcel.id"))
    accepted_at: Mapped[datetime | None]
    code_asked_at: Mapped[datetime | None]
    refused_at: Mapped[datetime | None]
    collector_name: Mapped[str | None] = mapped_column(Text)
    collector_at: Mapped[datetime | None]
    collector_gone_at: Mapped[datetime | None]
    code_was_replaced: Mapped[bool]


class PhoneCheckRow(Identified, Guarded, Updated, Base):
    """The code is worked out from the id and a key, and stands nowhere."""

    __tablename__ = "buyer_phone_check"
    __table_args__ = (
        UniqueConstraint("token_hash"),
        CheckConstraint("num_nonnulls(visit_id, token_hash) = 1", name="asked_by"),
        one_of("wish", *(wish.value for wish in Wish), name="wish"),
        one_of("language", "en", "sw", name="language"),
        Index(None, "parcel_id", "created_at"),
        Index(None, "expires_at"),
        Index(None, "created_at"),
    )

    parcel_id: Mapped[UUID | None] = mapped_column(ForeignKey("parcel.id"))
    visit_id: Mapped[UUID | None]
    token_hash: Mapped[bytes | None] = mapped_column(LargeBinary)
    wish: Mapped[str] = mapped_column(Text)
    wrong_tries: Mapped[int]
    expires_at: Mapped[datetime]
    used_at: Mapped[datetime | None]
    sent_at: Mapped[datetime | None]
    was_held: Mapped[bool]
    language: Mapped[str | None] = mapped_column(Text)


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
