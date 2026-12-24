from dataclasses import replace
from datetime import timedelta
from typing import get_args
from uuid import UUID, uuid4

import pytest
from sqlalchemy import text, update
from sqlalchemy.exc import DBAPIError, IntegrityError

from app.features.parcels.adapters import SqlParcels, parcel_values
from app.features.parcels.domain.facts import DualApproval
from app.features.parcels.domain.parcel import Parcel
from app.features.parcels.domain.record import (
    Cancellation,
    Dispute,
    DisputedArrival,
    DoorRefusal,
    UnconfirmedHandoff,
)
from app.features.parcels.ports import QuoteAlreadyBookedError, TrackingNumberTakenError
from app.features.parcels.tables import ParcelRow
from app.shared.errors import StaleVersion
from app.shared.scope import Scope
from app.shared.tenancy import within
from easylocker_rules import Holder
from easylocker_rules.custody import ParcelState


def loaded(begin, record):
    with begin() as uow:
        found = SqlParcels(uow.session, uow.context.now).get_for_custody(UUID(record.id))
        return found.record


@pytest.mark.parametrize("status", get_args(ParcelState))
def test_a_parcel_in_any_state_comes_back_as_it_was_stored(status, real, store, begin) -> None:
    route = "return" if status == "RETURNING" else "assigned" if status == "AT_HUB" else "outbound"
    record = store(real(status, route=route))

    assert loaded(begin, record) == record


def test_every_optional_part_comes_back(real, store, begin, world) -> None:
    now, later = world.now, world.now + timedelta(hours=1)
    rider, hub = Holder("RIDER", str(uuid4())), Holder("LOCATION", str(uuid4()))
    approval = DualApproval(str(uuid4()), str(uuid4()), "SELLER_UNREACHABLE", "Called twice")
    record = replace(
        real("DISPUTED"),
        dispute=Dispute("EMPTY", str(uuid4()), now, "IN_TRANSIT", DisputedArrival(later, True)),
        unconfirmed=(UnconfirmedHandoff(str(uuid4()), rider, hub, now),),
        failed_attempts=2,
        door_refusal=DoorRefusal(now),
        redirect_consent_at=now,
        deadline_paused=timedelta(hours=5, microseconds=3),
        deadline_extensions=1,
        custody_approval=approval,
        disposal_approval=approval,
        returned_at=later,
        cancellation=Cancellation("OTHER", "A note"),
    )

    assert loaded(begin, store(record)) == record


def test_every_command_from_every_state_survives_storage(
    real, store, begin, world, attempts
) -> None:
    """Saves whatever the aggregate allows, and reads the same record back."""
    saved = 0
    for status in get_args(ParcelState):
        record = store(real(status))
        with begin(record.seller_organisation_id) as uow:
            parcels = SqlParcels(uow.session, uow.context.now)
            parcel = parcels.get_for_custody(UUID(record.id))
            for command in ("cancel", "expire", "correct_recipient_phone"):
                try:
                    attempts[command](world, parcel)
                except Exception:  # noqa: S112
                    continue
                parcels.save(parcel)
                saved += 1
                break
        assert loaded(begin, record) == parcel.record
    assert saved >= 4


def test_a_save_over_a_newer_version_is_refused(real, store, begin, world) -> None:
    record = store(real("BOOKED"))
    with begin() as uow:
        parcels = SqlParcels(uow.session, uow.context.now)
        parcel = parcels.get_for_custody(UUID(record.id))
        uow.session.execute(
            within(update(ParcelRow), ParcelRow, Scope.all_organisations())
            .where(ParcelRow.id == UUID(record.id))
            .values(version=record.version + 1)
        )
        parcel.cancel("CHANGED_MIND", world.now)
        with pytest.raises(StaleVersion):
            parcels.save(parcel)
    assert loaded(begin, record).status == "BOOKED"


def test_a_taken_tracking_number_leaves_the_transaction_usable(real, store, begin) -> None:
    first = store(real("BOOKED"))
    seller_id = first.seller_organisation_id
    clash = replace(real("BOOKED", seller_id), tracking_number=first.tracking_number)
    second = real("BOOKED", seller_id)
    with begin() as uow:
        parcels = SqlParcels(uow.session, uow.context.now)
        with pytest.raises(TrackingNumberTakenError):
            parcels.add(Parcel(clash))
        parcels.add(Parcel(second))
    assert loaded(begin, second) == second


def test_a_quote_books_one_parcel(real, store, begin) -> None:
    first = store(real("BOOKED"))
    again = replace(real("BOOKED"), price=first.price)
    with pytest.raises(QuoteAlreadyBookedError), begin() as uow:
        SqlParcels(uow.session, uow.context.now).add(Parcel(again))


@pytest.mark.parametrize(
    ("change", "constraint"),
    [
        ("status = 'SHIPPED'", "ck_parcel_status"),
        ("status = 'DELIVERED'", "ck_parcel_delivery"),
        ("holder_kind = 'RECIPIENT', holder_id = id", "ck_parcel_delivery"),
        ("holder_id = gen_random_uuid()", "ck_parcel_own_holder"),
        ("status = 'DISPUTED'", "ck_parcel_dispute"),
        ("status = 'AT_POINT', pickup_deadline = NULL", "ck_parcel_waiting_has_deadline"),
        ("status = 'IN_CUSTODY'", "ck_parcel_custody_has_start"),
        ("destination_location_id = NULL", "ck_parcel_destination"),
        ("destination_kind = 'DOOR'", "ck_parcel_destination"),
        ("destination_kind = 'LOCKER', cod_expected = 1", "ck_parcel_no_cod_at_locker"),
        ("cod_expected = -1", "ck_parcel_amounts"),
        ("platform_fee = price_total + 1", "ck_parcel_amounts"),
        ("weight_g = 0", "ck_parcel_size"),
        ("unconfirmed_handoffs = '{}'", "ck_parcel_unconfirmed"),
    ],
)
def test_the_database_refuses_an_impossible_parcel(
    real, store, begin, change: str, constraint: str
) -> None:
    record = store(real("BOOKED"))
    with pytest.raises(IntegrityError, match=constraint), begin() as uow:
        uow.session.connection().execute(text(f"UPDATE parcel SET {change}"))  # noqa: S608
    assert loaded(begin, record) == record


def test_a_parcel_cannot_go_to_another_sellers_address(real, begin, seller, rival) -> None:
    address = rival.address()
    record = real(
        "BOOKED",
        seller.organisation_id,
        destination=real("OUT_FOR_DELIVERY").destination,
        named={"address-1": address["id"]},
    )
    record = replace(record, destination=replace(record.destination, address_id=address["id"]))
    with pytest.raises(IntegrityError, match="fk_parcel_"), begin() as uow:
        SqlParcels(uow.session, uow.context.now).add(Parcel(record))


@pytest.mark.parametrize(
    "change", ["UPDATE parcel_event SET type = 'x'", "DELETE FROM parcel_event"]
)
def test_parcel_history_cannot_be_changed(seller, begin, rows, change: str) -> None:
    seller.book()
    with pytest.raises(DBAPIError, match="permission denied"), begin() as uow:
        uow.session.connection().execute(text(change))
    assert rows("parcel_event") == 1


def test_a_parcel_cannot_be_deleted(seller, begin, rows) -> None:
    seller.book()
    with pytest.raises(DBAPIError, match="permission denied"), begin() as uow:
        uow.session.connection().execute(text("DELETE FROM parcel"))
    assert rows("parcel") == 1


def test_every_column_is_written_from_the_record(real) -> None:
    written = set(parcel_values(real("BOOKED")))
    mapped = {column.key for column in ParcelRow.__mapper__.column_attrs}

    assert mapped - written == {"id", "version", "created_at", "updated_at"}
