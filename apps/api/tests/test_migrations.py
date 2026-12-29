import re
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

import psycopg
import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
from alembic.script import ScriptDirectory
from devdb import schema
from devdb.callers import TEST_KEYS
from devdb.fixtures import Database
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.exc import DBAPIError, OperationalError

from app.main import create_app
from app.models import metadata
from app.shared import table_access
from app.shared.database import APPEND_ONLY
from app.shared.schema_revision import REQUIRED_REVISION, SchemaState, schema_state
from app.shared.settings import Settings

MOMENT = datetime(2030, 3, 4, tzinfo=timezone.utc)
RESERVED: set[int] = set()
"""Numbers another branch has taken and not merged yet."""


def app_connection(database: Database) -> psycopg.Connection:
    return psycopg.connect(database.app_url.replace("+psycopg", ""), autocommit=True)


def relations(database: Database) -> set[str]:
    with database.cluster.connect_admin(database.name) as connection:
        rows = connection.execute(
            "SELECT relname FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace"
            " WHERE n.nspname = 'public'"
        )
        return {row[0] for row in rows}


def functions(database: Database) -> set[str]:
    with database.cluster.connect_admin(database.name) as connection:
        rows = connection.execute(
            "SELECT proname FROM pg_proc WHERE pronamespace = 'public'::regnamespace"
        )
        return {row[0] for row in rows}


def columns(database: Database) -> set[tuple[str, str, str, str]]:
    with database.cluster.connect_admin(database.name) as connection:
        rows = connection.execute(
            "SELECT table_name, column_name, data_type, is_nullable"
            " FROM information_schema.columns WHERE table_schema = 'public'"
        )
        return set(rows)


def test_upgrade_to_head_and_back_one_step(empty_database: Database) -> None:
    def everything() -> tuple[object, ...]:
        found = (relations, functions, columns, described_schema)
        return tuple(describe(empty_database) for describe in found)

    schema.upgrade(empty_database.owner_url)
    at_head = everything()

    schema.downgrade(empty_database.owner_url, "-1")
    assert everything() != at_head

    schema.upgrade(empty_database.owner_url)
    assert everything() == at_head


def test_downgrade_to_base_leaves_nothing_behind(empty_database: Database) -> None:
    schema.upgrade(empty_database.owner_url)
    schema.downgrade(empty_database.owner_url, "base")

    assert relations(empty_database) == {"alembic_version", "alembic_version_pkc"}
    assert functions(empty_database) == set()


def test_models_and_migrations_agree(fresh_database: Database) -> None:
    schema.check(fresh_database.owner_url)


def described_schema(database: Database) -> set[tuple[str, str]]:
    """Models cannot say that a constraint is not validated yet, so that is left out."""
    with database.cluster.connect_admin(database.name) as connection:
        constraints = connection.execute(
            "SELECT conname, pg_get_constraintdef(oid) FROM pg_constraint"
            " WHERE connamespace = 'public'::regnamespace"
            " AND conrelid IS DISTINCT FROM to_regclass('alembic_version')"
        ).fetchall()
        indexes = connection.execute(
            "SELECT indexname, indexdef FROM pg_indexes"
            " WHERE schemaname = 'public' AND tablename <> 'alembic_version'"
        ).fetchall()
    return {(row[0], row[1].removesuffix(" NOT VALID")) for row in constraints + indexes}


def test_a_new_foreign_key_waits_for_the_next_release_to_be_validated(
    fresh_database: Database,
) -> None:
    """The next migration validates it and empties this list."""
    with fresh_database.cluster.connect_admin(fresh_database.name) as connection:
        waiting = connection.execute(
            "SELECT conname FROM pg_constraint WHERE NOT convalidated"
        ).fetchall()
    assert waiting == [("fk_capacity_hold_parcel_id_parcel",)]


def test_constraints_and_indexes_agree_to_the_letter(
    fresh_database: Database, empty_database: Database
) -> None:
    engine = create_engine(empty_database.owner_url)
    metadata.create_all(engine)
    engine.dispose()

    assert described_schema(fresh_database) == described_schema(empty_database)


def test_readiness_expects_the_newest_revision() -> None:
    assert int(schema.head_revision()) == REQUIRED_REVISION


def test_the_migrations_have_one_head() -> None:
    heads = ScriptDirectory(str(schema.MIGRATIONS)).get_heads()
    assert heads == [f"{REQUIRED_REVISION:04}"]


def test_revisions_are_numbered_in_order() -> None:
    numbers = sorted(schema.revisions())

    assert all(re.fullmatch(r"\d{4}", number) for number in numbers)
    taken = [int(number) for number in numbers]
    assert not RESERVED & set(taken), "this number is no longer free: take it out of RESERVED"
    assert sorted([*taken, *RESERVED]) == list(range(1, len(taken) + len(RESERVED) + 1))


@pytest.mark.parametrize(
    "statement",
    [
        "ALTER TABLE alembic_version ADD COLUMN extra int",
        "DROP TABLE alembic_version",
        "TRUNCATE alembic_version",
        "UPDATE alembic_version SET version_num = '9999'",
        "CREATE TABLE intruder (id int)",
        "CREATE TEMPORARY TABLE intruder (id int)",
        "CREATE SCHEMA intruder",
        "CREATE OR REPLACE FUNCTION refuse_mutation() RETURNS trigger"
        " LANGUAGE plpgsql AS 'BEGIN RETURN NEW; END'",
        "SET ROLE easylocker_owner",
        "CREATE ROLE intruder",
    ],
)
def test_app_role_cannot_change_the_schema(database: Database, statement: str) -> None:
    with (
        app_connection(database) as connection,
        pytest.raises(psycopg.errors.InsufficientPrivilege),
    ):
        connection.execute(statement)


def test_append_only_tables_refuse_update(fresh_database: Database) -> None:
    engine = create_engine(fresh_database.owner_url)
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE sample_history (id int PRIMARY KEY)"))
        with Operations.context(MigrationContext.configure(connection)):
            table_access.make_append_only("sample_history")
        connection.execute(text("INSERT INTO sample_history VALUES (1)"))

    mutations = (
        "UPDATE sample_history SET id = 2",
        "DELETE FROM sample_history",
        "TRUNCATE sample_history",
    )
    for mutation in mutations:
        with pytest.raises(DBAPIError, match="append-only"), engine.begin() as connection:
            connection.execute(text(mutation))
        with (
            app_connection(fresh_database) as restricted,
            pytest.raises(psycopg.errors.InsufficientPrivilege),
        ):
            restricted.execute(mutation)

    with app_connection(fresh_database) as restricted:
        restricted.execute("INSERT INTO sample_history VALUES (2)")
        assert restricted.execute("SELECT count(*) FROM sample_history").fetchone() == (2,)
    engine.dispose()


def test_every_append_only_model_is_protected_in_the_database(database: Database) -> None:
    with database.cluster.connect_admin(database.name) as connection:
        for table in metadata.tables.values():
            privileges = connection.execute(
                "SELECT has_table_privilege('easylocker_app', %(t)s, 'UPDATE'),"
                " has_table_privilege('easylocker_app', %(t)s, 'DELETE'),"
                " has_any_column_privilege('easylocker_app', %(t)s, 'UPDATE')",
                {"t": table.name},
            ).fetchone()
            guarded = connection.execute(
                "SELECT count(*) FROM pg_trigger t JOIN pg_proc p ON p.oid = t.tgfoid"
                " WHERE t.tgrelid = %s::regclass AND p.proname = 'refuse_mutation'"
                " AND t.tgenabled = 'A'",
                (table.name,),
            ).fetchone()
            protected = privileges == (False, False, False) and guarded == (1,)
            assert protected == bool(table.info.get(APPEND_ONLY)), table.name


def test_required_append_only_tables_are_marked() -> None:
    marked = {table.name for table in metadata.tables.values() if table.info.get(APPEND_ONLY)}

    assert marked >= {
        "audit_entry",
        "opening_exception",
        "opening_hours",
        "organisation_decision",
        "parcel_event",
        "rate_rule",
        "setting",
    }


def test_replica_mode_does_not_skip_the_append_only_guard(fresh_database: Database) -> None:
    with fresh_database.cluster.connect_admin(fresh_database.name) as connection:
        connection.execute("SET session_replication_role = replica")
        with pytest.raises(psycopg.errors.RestrictViolation, match="append-only"):
            connection.execute("UPDATE audit_entry SET action = 'forged'")


def test_only_tables_that_expire_grant_delete(fresh_database: Database) -> None:
    with fresh_database.cluster.connect_admin(fresh_database.name) as connection:
        deletable = {
            table
            for table in metadata.tables
            if connection.execute(
                "SELECT has_table_privilege('easylocker_app', %s, 'DELETE')", (table,)
            ).fetchone()
            == (True,)
        }
    assert deletable == {
        "event_position",
        "idempotency_record",
        "message_early_report",
        "buyer_visit",
        "buyer_link",
        "buyer_phone_check",
        "case_photo",
    }


def test_two_deployments_cannot_migrate_at_once(empty_database: Database) -> None:
    owner = create_engine(empty_database.owner_url)
    with owner.begin() as other:
        other.execute(text("SELECT pg_advisory_xact_lock(7310194)"))
        with pytest.raises(OperationalError, match="lock timeout"):
            schema.upgrade(empty_database.owner_url)
        assert "outbox" not in relations(empty_database)

    schema.upgrade(empty_database.owner_url)
    assert "outbox" in relations(empty_database)
    owner.dispose()


class OldRecords:
    """Rows written before an upgrade, without the ones they refer to."""

    def __init__(self, database: Database) -> None:
        self._database = database

    def _add(self, table: str, **values: object) -> UUID:
        row = {"id": uuid4(), **values}
        columns, marks = ", ".join(row), ", ".join(f"%({name})s" for name in row)
        with self._database.cluster.connect_admin(self._database.name) as connection:
            connection.execute("SET session_replication_role = replica")
            connection.execute(
                f"INSERT INTO {table} ({columns}, created_at, updated_at)"  # noqa: S608
                f" VALUES ({marks}, now(), now())",
                row,
            )
        return row["id"]

    def seller(self) -> UUID:
        return self._add(
            "organisation", version=1, kind="seller", code=uuid4().hex, legal_type="business",
            name="Shop", country="KE", phone="+254712000999", status="active", kyc_level=0,
            limits="{}",
        )  # fmt: skip

    def location(self) -> UUID:
        text = dict.fromkeys(("name", "address", "area", "area_key"), "Hub")
        size = dict.fromkeys(("max_length_mm", "max_width_mm", "max_height_mm"), 1)
        return self._add(
            "location", version=1, organisation_id=uuid4(), kind="hub", code=uuid4().hex, **text,
            latitude=0, longitude=0, timezone="Africa/Nairobi", status="active",
            capabilities="{}", **size, max_weight_g=1, schedule_version=0,
        )  # fmt: skip

    def parcel(
        self, status: str, holder_kind: str, holder: UUID, to: UUID, expects: int = 0
    ) -> UUID:
        seller = holder if holder_kind == "SELLER" else uuid4()
        size = dict.fromkeys(("length_mm", "width_mm", "height_mm", "weight_g"), 1)
        nothing = dict.fromkeys(("price_total", "platform_fee", "failed_attempts"), 0)
        return self._add(
            "parcel", version=1, seller_organisation_id=seller, tracking_number=uuid4().hex,
            booked_via="PORTAL", recipient_name="Test", recipient_phone="+254712000998", **size,
            contents="Test", prohibited_ack_at=MOMENT, service="STANDARD",
            destination_kind="POINT", destination_location_id=to, quote_id=uuid4(), **nothing,
            cod_expected=expects, currency="KES", price_breakdown="[]", status=status,
            holder_kind=holder_kind,
            holder_id=holder, unconfirmed_handoffs="[]", pickup_deadline=MOMENT,
            deadline_paused=timedelta(0), deadline_extensions=0,
        )  # fmt: skip

    def hold(self, parcel: UUID, location: UUID, kind: str) -> UUID:
        ends = MOMENT if kind == "reserved" else None
        return self._add(
            "capacity_hold", parcel_id=parcel, location_id=location, kind=kind,
            size_class="any", expires_at=ends,
        )  # fmt: skip


def test_parcels_already_on_their_way_through_are_counted_after_the_upgrade(
    empty_database: Database,
) -> None:
    schema.upgrade(empty_database.owner_url, "0010")
    old = OldRecords(empty_database)
    hub, shop = old.location(), old.location()
    without_place = old.parcel("AT_HUB", "LOCATION", hub, to=shop)
    with_place = old.parcel("AT_HUB", "LOCATION", hub, to=shop)
    old.hold(with_place, shop, "reserved")
    old.hold(old.parcel("AT_POINT", "LOCATION", shop, to=shop), shop, "occupied")
    old.parcel("LOST", "LOCATION", hub, to=shop)
    old.parcel("IN_TRANSIT", "RIDER", uuid4(), to=shop)

    schema.upgrade(empty_database.owner_url)

    with empty_database.cluster.connect_admin(empty_database.name) as connection:
        counted = connection.execute("SELECT parcel_id, location_id FROM passing_parcel")
        assert set(counted) == {(without_place, hub), (with_place, hub)}


def test_a_parcel_already_on_the_road_keeps_its_place_after_the_upgrade(
    empty_database: Database,
) -> None:
    schema.upgrade(empty_database.owner_url, "0011")
    old = OldRecords(empty_database)
    shop, rider = old.location(), uuid4()
    old.hold(old.parcel("READY", "SELLER", rider, to=shop), shop, "reserved")
    moving = old.hold(old.parcel("IN_TRANSIT", "RIDER", rider, to=shop), shop, "reserved")

    def without_end() -> set[UUID]:
        with empty_database.cluster.connect_admin(empty_database.name) as connection:
            found = connection.execute("SELECT id FROM capacity_hold WHERE expires_at IS NULL")
            return {row[0] for row in found}

    schema.upgrade(empty_database.owner_url)
    assert without_end() == {moving}
    schema.downgrade(empty_database.owner_url, "0011")
    assert without_end() == set()


def test_a_parcel_that_already_expects_a_payment_gets_a_record_after_the_upgrade(
    empty_database: Database,
) -> None:
    schema.upgrade(empty_database.owner_url, "0014")
    old = OldRecords(empty_database)
    shop, seller = old.location(), old.seller()
    owes = old.parcel("BOOKED", "SELLER", seller, to=shop, expects=500)
    old.parcel("BOOKED", "SELLER", seller, to=shop)

    schema.upgrade(empty_database.owner_url)

    with empty_database.cluster.connect_admin(empty_database.name) as connection:
        found = connection.execute(
            "SELECT parcel_id, seller_organisation_id, expected, currency, status, payee_till,"
            " version FROM cod_record"
        ).fetchall()
    assert found == [(owes, seller, 500, "KES", "EXPECTED", None, 1)]
    schema.downgrade(empty_database.owner_url, "0014")
    assert not {"cod_record", "seller_profile"} & relations(empty_database)


def test_a_claim_that_waits_is_closed_when_the_schema_goes_back(empty_database: Database) -> None:
    schema.upgrade(empty_database.owner_url)
    event, parcel = uuid4(), uuid4()
    with empty_database.cluster.connect_admin(empty_database.name) as connection:
        connection.execute("SET session_replication_role = replica")
        connection.execute(
            "INSERT INTO device_event_outcome (device_event_id, applied_state, flags, own_flags,"
            " parcel_id, received_at, awaiting_confirmation)"
            " VALUES (%s, 'pending', '{}', '{}', %s, now(), false)",
            (event, parcel),
        )

    schema.downgrade(empty_database.owner_url, "0016")

    with empty_database.cluster.connect_admin(empty_database.name) as connection:
        left = connection.execute("SELECT applied_state, parcel_id FROM device_event_outcome")
        assert left.fetchall() == [("applied", None)]


def test_open_tasks_survive_the_upgrade_that_brings_messages_and_the_way_back(
    empty_database: Database,
) -> None:
    schema.upgrade(empty_database.owner_url, "0034")
    old = OldRecords(empty_database)
    parcel = old.parcel("IN_TRANSIT", "RIDER", uuid4(), uuid4())

    def task(kind: str, **about: object) -> None:
        old._add(
            "custody_exception", version=1, kind=kind, status="open", device_event_ids=[], **about
        )

    def tasks() -> set[str]:
        with empty_database.cluster.connect_admin(empty_database.name) as connection:
            found = connection.execute("SELECT kind FROM custody_exception").fetchall()
        return {kind for (kind,) in found}

    kept = {"standing_still", "code_locked", "phone_on_hold", "released_in_fault"}
    task("standing_still", parcel_id=parcel)
    task("code_locked", parcel_id=parcel)
    task("released_in_fault", parcel_id=parcel)
    task("phone_on_hold", person_id=uuid4())

    schema.upgrade(empty_database.owner_url)
    assert tasks() == kept
    task("message_not_delivered", parcel_id=parcel)
    with pytest.raises(psycopg.errors.UniqueViolation):
        task("message_not_delivered", parcel_id=parcel)

    schema.downgrade(empty_database.owner_url, "0034")
    assert tasks() == kept
    assert "message" not in relations(empty_database)


def test_what_a_device_was_told_to_forget_survives_the_upgrade_and_the_way_back(
    empty_database: Database,
) -> None:
    schema.upgrade(empty_database.owner_url, "0017")
    device, forgotten, held = uuid4(), uuid4(), uuid4()

    def message(number: int, action: str, grant: UUID) -> None:
        batch = uuid4()
        armed = action == "arm"
        with empty_database.cluster.connect_admin(empty_database.name) as connection:
            connection.execute("SET session_replication_role = replica")
            connection.execute(
                "INSERT INTO grant_batch (id, device_id, sequence, key_id, signature, sent_at)"
                " VALUES (%s, %s, %s, 'k', decode(repeat('00', 64), 'hex'), now())",
                (batch, device, number),
            )
            hand_off = ("RIDER", uuid4(), "RECIPIENT", uuid4(), uuid4(), b"v" * 32)
            connection.execute(
                "INSERT INTO grant_batch_item (id, grant_batch_id, device_id, access_grant_id,"
                " action, from_kind, from_id, to_kind, to_id, handover_id, verifier)"
                " VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
                (uuid4(), batch, device, grant, action, *(hand_off if armed else [None] * 6)),
            )

    def rows(what: str) -> list[tuple]:
        with empty_database.cluster.connect_admin(empty_database.name) as connection:
            return connection.execute(f"SELECT {what} FROM grant_batch_item").fetchall()  # noqa: S608

    message(1, "arm", forgotten)
    message(2, "arm", held)
    message(3, "revoke", forgotten)
    schema.upgrade(empty_database.owner_url, "0018")
    assert set(rows("access_grant_id, action, forgotten_at IS NOT NULL")) == {
        (forgotten, "arm", True),
        (held, "arm", False),
        (forgotten, "revoke", False),
    }
    message(4, "arm", forgotten)

    schema.downgrade(empty_database.owner_url, "0017")

    assert sorted(rows("access_grant_id, action")) == sorted(
        [(forgotten, "arm"), (forgotten, "revoke"), (held, "arm")]
    )


def test_app_start_does_not_migrate(empty_database: Database) -> None:
    settings = Settings(
        _env_file=None,
        database_url=empty_database.app_url,
        redis_url="redis://localhost:1/0",
        environment="test",
        **TEST_KEYS,
    )

    with TestClient(create_app(settings)) as client:
        assert client.get("/health/live").status_code == 200

    assert relations(empty_database) == set()
    assert functions(empty_database) == set()


@pytest.mark.parametrize("revision", ["abc123", ""])
def test_an_unreadable_revision_is_not_ready(fresh_database: Database, revision: str) -> None:
    with fresh_database.cluster.connect_admin(fresh_database.name) as connection:
        connection.execute("UPDATE alembic_version SET version_num = %s", (revision,))
    engine = create_engine(fresh_database.app_url)

    assert schema_state(engine) is SchemaState.BEHIND
    engine.dispose()
