import re

import psycopg
import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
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

RESERVED: set[int] = {7, 8, 9}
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


def test_upgrade_to_head_and_back_one_step(empty_database: Database) -> None:
    schema.upgrade(empty_database.owner_url)
    at_head = relations(empty_database), functions(empty_database)

    schema.downgrade(empty_database.owner_url, "-1")
    assert (relations(empty_database), functions(empty_database)) != at_head

    schema.upgrade(empty_database.owner_url)
    assert (relations(empty_database), functions(empty_database)) == at_head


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
    assert deletable == {"idempotency_record"}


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
