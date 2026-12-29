import hashlib
import hmac
import secrets
from dataclasses import fields
from datetime import datetime
from typing import cast
from uuid import UUID, uuid4

from sqlalchemy import ColumnElement, and_, delete, func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.features.buyers.domain.phone_check import KEPT_FOR, PhoneCheck, Wish
from app.features.buyers.domain.visit import ParcelLink, Standing, Visit
from app.features.buyers.ports import KnownParcel, Said
from app.features.buyers.tables import BuyerLinkRow, BuyerParcelRow, BuyerVisitRow, PhoneCheckRow
from app.features.parcels.queries import ParcelContact, contact_of, contact_with_number
from app.shared.keys import KeyRing
from app.shared.scope import Scope
from app.shared.secret import Secret
from app.shared.tenancy import SCOPED, within
from easylocker_rules.custody import ParcelState

CHECK_DIGITS = 6


class RandomVisitTokens:
    """256 random bits, so a plain hash cannot be guessed back. A phone number can, so its mark
    needs the token, which is stored nowhere."""

    def new(self) -> Secret:
        return Secret(secrets.token_urlsafe(32))

    def hash(self, token: Secret) -> bytes:
        return hashlib.sha256(token.reveal().encode()).digest()

    def mark(self, token: Secret, phone: Secret) -> bytes:
        return hmac.digest(token.reveal().encode(), phone.reveal().encode(), "sha256")


class ParcelsByContact:
    def __init__(self, session: Session) -> None:
        self._session = session

    def with_number(self, number: Secret) -> KnownParcel | None:
        return _known(contact_with_number(self._session, number.reveal()))

    def with_id(self, parcel_id: UUID, scope: Scope | None = None) -> KnownParcel | None:
        return _known(contact_of(self._session, parcel_id, scope))


def _known(found: ParcelContact | None) -> KnownParcel | None:
    if found is None:
        return None
    return KnownParcel(
        id=found.id,
        number=Secret(found.tracking_number),
        phone=Secret(found.recipient_phone),
        status=cast(ParcelState, found.status),
        changed_at=found.changed_at,
    )


class SqlVisits:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, visit: Visit) -> None:
        self._session.add(BuyerVisitRow(**{**vars(visit), "standing": visit.standing.value}))
        self._session.flush()

    def save(self, visit: Visit) -> None:
        self._session.execute(
            within(update(BuyerVisitRow), BuyerVisitRow, BuyerVisitRow.id == visit.id)
            .values(
                standing=visit.standing.value,
                phone_checked_until=visit.phone_checked_until,
                expires_at=visit.expires_at,
                updated_at=visit.updated_at,
            )
            .execution_options(synchronize_session=False)
        )

    def with_token(self, token_hash: bytes) -> Visit | None:
        mine = BuyerVisitRow.token_hash == token_hash
        row = self._session.scalars(
            within(select(BuyerVisitRow), BuyerVisitRow, mine).execution_options(
                populate_existing=True
            )
        ).one_or_none()
        if row is None:
            return None
        return Visit(
            id=row.id,
            parcel_id=row.parcel_id,
            token_hash=row.token_hash,
            phone_mark=row.phone_mark,
            standing=Standing(row.standing),
            expires_at=row.expires_at,
            created_at=row.created_at,
            updated_at=row.updated_at,
            phone_checked_until=row.phone_checked_until,
        )

    def end(self, visit: Visit) -> None:
        self._session.execute(
            within(delete(BuyerVisitRow), BuyerVisitRow, BuyerVisitRow.id == visit.id)
        )


_SAID = tuple(item.name for item in fields(Said) if item.name != "parcel_id")


class SqlWhatTheySaid:
    def __init__(self, session: Session, now: datetime) -> None:
        self._session = session
        self._now = now

    def of(self, parcel_id: UUID) -> Said:
        return self._read(parcel_id, lock=False) or Said(parcel_id)

    def lock(self, parcel_id: UUID) -> Said:
        """One recipient after the other, also the first time."""
        self._session.execute(
            insert(BuyerParcelRow)
            .values(
                id=uuid4(),
                parcel_id=parcel_id,
                code_was_replaced=False,
                created_at=self._now,
                updated_at=self._now,
            )
            .on_conflict_do_nothing(index_elements=["parcel_id"])
            .execution_options(**{SCOPED: frozenset({BuyerParcelRow.__table__})})
        )
        found = self._read(parcel_id, lock=True)
        if found is None:
            raise LookupError("a row that was just added is there")
        return found

    def save(self, said: Said) -> None:
        self._session.execute(
            within(
                update(BuyerParcelRow), BuyerParcelRow, BuyerParcelRow.parcel_id == said.parcel_id
            )
            .values(**{name: getattr(said, name) for name in _SAID}, updated_at=self._now)
            .execution_options(synchronize_session=False)
        )

    def _read(self, parcel_id: UUID, *, lock: bool) -> Said | None:
        row = BuyerParcelRow
        wanted = select(*(getattr(row, name) for name in _SAID))
        statement = within(wanted, row, row.parcel_id == parcel_id)
        if lock:
            statement = statement.with_for_update()
        found = self._session.execute(statement).one_or_none()
        return Said(parcel_id, **found._mapping) if found else None


class KeyedCheckCodes:
    """Six digits that follow from the check and a key. Another release or server works out the same
    ones, and nobody can read them anywhere."""

    def __init__(self, keys: KeyRing) -> None:
        self._keys = keys

    def of(self, check_id: UUID) -> Secret:
        return self._drawn(self._keys.keys[self._keys.current], check_id)

    def matches(self, check_id: UUID, code: Secret) -> bool:
        return any([self._drawn(key, check_id) == code for key in self._keys.keys.values()])

    def _drawn(self, key: bytes, check_id: UUID) -> Secret:
        drawn = hmac.digest(key, b"phone-check\0" + check_id.bytes, "sha256")
        return Secret(f"{int.from_bytes(drawn, 'big') % 10**CHECK_DIGITS:0{CHECK_DIGITS}d}")


class SqlPhoneChecks:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, check: PhoneCheck) -> None:
        self._session.add(PhoneCheckRow(**{**vars(check), "wish": check.wish.value}))
        self._session.flush()

    def save(self, check: PhoneCheck) -> None:
        self._session.execute(
            within(update(PhoneCheckRow), PhoneCheckRow, PhoneCheckRow.id == check.id)
            .values(
                wrong_tries=check.wrong_tries,
                used_at=check.used_at,
                sent_at=check.sent_at,
                was_held=check.was_held,
                updated_at=check.updated_at,
            )
            .execution_options(synchronize_session=False)
        )

    def newest_of(self, parcel_id: UUID) -> PhoneCheck | None:
        return self._one(PhoneCheckRow.parcel_id == parcel_id)

    def with_token(self, token_hash: bytes) -> PhoneCheck | None:
        return self._one(PhoneCheckRow.token_hash == token_hash)

    def with_id(self, check_id: UUID) -> PhoneCheck | None:
        return self._one(PhoneCheckRow.id == check_id)

    def sent_since(self, moment: datetime) -> int:
        return self._count(PhoneCheckRow.sent_at >= moment)

    def any_held_since(self, moment: datetime) -> bool:
        held = and_(PhoneCheckRow.was_held, PhoneCheckRow.created_at >= moment)
        return self._count(held) > 0

    def _count(self, condition: ColumnElement[bool]) -> int:
        counted = within(select(func.count()).select_from(PhoneCheckRow), PhoneCheckRow, condition)
        return self._session.scalar(counted) or 0

    def _one(self, condition: ColumnElement[bool]) -> PhoneCheck | None:
        row = self._session.scalars(
            within(select(PhoneCheckRow), PhoneCheckRow, condition)
            .order_by(PhoneCheckRow.created_at.desc(), PhoneCheckRow.id)
            .limit(1)
            .with_for_update()
            .execution_options(populate_existing=True)
        ).one_or_none()
        if row is None:
            return None
        kept = {item.name: getattr(row, item.name) for item in fields(PhoneCheck)}
        return PhoneCheck(**{**kept, "wish": Wish(row.wish)})


class SqlLinks:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, link: ParcelLink) -> None:
        self._session.add(BuyerLinkRow(**vars(link)))
        self._session.flush()

    def save(self, link: ParcelLink) -> None:
        self._session.execute(
            within(update(BuyerLinkRow), BuyerLinkRow, BuyerLinkRow.id == link.id)
            .values(opened_by=link.opened_by, updated_at=link.updated_at)
            .execution_options(synchronize_session=False)
        )

    def with_token(self, token_hash: bytes) -> ParcelLink | None:
        mine = BuyerLinkRow.token_hash == token_hash
        row = self._session.scalars(
            within(select(BuyerLinkRow), BuyerLinkRow, mine)
            .with_for_update()
            .execution_options(populate_existing=True)
        ).one_or_none()
        if row is None:
            return None
        return ParcelLink(
            id=row.id,
            parcel_id=row.parcel_id,
            token_hash=row.token_hash,
            phone_mark=row.phone_mark,
            expires_at=row.expires_at,
            opened_by=row.opened_by,
            created_at=row.created_at,
            updated_at=row.updated_at,
        )


def forget_expired(session: Session, now: datetime, limit: int) -> int:
    """Checks are kept a little longer, to count how many were sent."""
    removed = 0
    ends = ((BuyerVisitRow, now), (BuyerLinkRow, now), (PhoneCheckRow, now - KEPT_FOR))
    for row, end in ends:
        over = row.expires_at <= end
        due = within(select(row.id), row, over).limit(limit).with_for_update(skip_locked=True)
        gone = session.scalars(
            within(delete(row), row, row.id.in_(due))
            .returning(row.id)
            .execution_options(synchronize_session=False)
        )
        removed += len(gone.all())
    return removed
