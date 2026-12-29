"""Reads the plans Postgres makes for the real statements, on a table with many sellers."""

import json
from collections.abc import Iterator
from datetime import timedelta
from typing import Any
from uuid import UUID, uuid4

import pytest
from devdb.clock import FrozenClock
from devdb.fixtures import Database
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session

from app.features.identity.domain.roles import OrganisationKind, Role, access_of
from app.features.parcels.fakes import FakeLocations, FakeParties, FakePayments, NobodyObjects
from app.features.parcels.policy import ParcelPolicy
from app.features.parcels.queries import ParcelFilter, ParcelQueries, RecipientQueries
from app.shared.pagination import Cursor, PageRequest
from app.shared.request_context import Actor

SELLERS, EACH = 20, 1_000
TOTAL = SELLERS * EACH

SEED = f"""
CREATE TEMP TABLE maker AS
  SELECT n, ('00000000-0000-4000-8000-' || lpad((n % {SELLERS})::text, 12, '0'))::uuid AS seller,
         (ARRAY['DELIVERED','DELIVERED','DELIVERED','DELIVERED','RETURNED','CANCELLED','AT_HUB',
                'READY','DELIVERED','BOOKED'])[1 + (n / {SELLERS}) % 10] AS status
  FROM generate_series(1, {TOTAL}) AS n;
INSERT INTO organisation (id, version, created_at, updated_at, kind, code, legal_type, name,
  country, phone, status, kyc_level, limits)
SELECT DISTINCT seller, 1, now(), now(), 'seller', seller::text, 'business', 'Shop', 'KE',
  '+254700000000', 'active', 0, '{{}}'::jsonb FROM maker;
INSERT INTO parcel (id, version, created_at, updated_at, seller_organisation_id, tracking_number,
  booked_via, recipient_name, recipient_phone, length_mm, width_mm, height_mm, weight_g, contents,
  prohibited_ack_at, service, destination_kind, destination_location_id, quote_id, price_total,
  platform_fee, currency, price_breakdown, cod_expected, status, holder_kind, holder_id,
  unconfirmed_handoffs, failed_attempts, deadline_paused, deadline_extensions, delivered_at,
  delivered_by_device_id, delivered_from_kind, delivered_from_id, delivered_from_status)
SELECT id, 1, at, at, seller, 'T' || n, 'PORTAL', 'Person' || n % 5000 || ' Family' || n % 700,
  '+2547' || lpad((n * 7919 % 100000000)::text, 8, '0'), 1, 1, 1, 1, 'x', at, 'STANDARD',
  CASE WHEN n / {SELLERS} % 10 = 3 THEN 'LOCKER' ELSE 'POINT' END, gen_random_uuid(),
  gen_random_uuid(), 1, 0, 'KES', '[]', 0, status,
  CASE status WHEN 'DELIVERED' THEN 'RECIPIENT' ELSE 'SELLER' END,
  CASE status WHEN 'DELIVERED' THEN id ELSE seller END, '[]', 0, '0', 0,
  CASE status WHEN 'DELIVERED' THEN at END,
  CASE status WHEN 'DELIVERED' THEN id END, CASE status WHEN 'DELIVERED' THEN 'LOCATION' END,
  CASE status WHEN 'DELIVERED' THEN id END, CASE status WHEN 'DELIVERED' THEN 'AT_POINT' END
FROM (SELECT *, gen_random_uuid() AS id,
      timestamptz '2030-01-01' + n * interval '1 minute' AS at FROM maker) AS made;
INSERT INTO saved_recipient (id, version, created_at, updated_at, organisation_id, name, phone)
SELECT gen_random_uuid(), 1, now(), now(), seller, 'Person' || n, '+2547' || lpad(n::text, 8, '0')
FROM maker;
UPDATE parcel SET status = 'IN_TRANSIT' WHERE status = 'AT_HUB' AND created_at < '2030-01-02';
"""  # noqa: S608

ACTOR = Actor.person(
    uuid4(),
    UUID("00000000-0000-4000-8000-000000000003"),
    access=access_of([Role.SELLER_ADMIN], OrganisationKind.SELLER),
)
STAFF = Actor.person(uuid4(), uuid4(), access=access_of([Role.SUPPORT], OrganisationKind.OPERATOR))
START = FrozenClock().now().replace(day=1, hour=0)


@pytest.fixture(scope="module")
def crowded(postgres_cluster: Any, migrated_template: str) -> Iterator[Database]:
    name = f"plans_{uuid4().hex[:8]}"
    postgres_cluster.create_database(name, template=migrated_template)
    with postgres_cluster.connect_admin(name) as connection:
        connection.execute(SEED)
        connection.execute("VACUUM ANALYZE parcel")
        connection.execute("VACUUM ANALYZE saved_recipient")
    yield Database(postgres_cluster, name)
    postgres_cluster.drop_database(name)


@pytest.fixture
def session(crowded: Database) -> Iterator[Session]:
    engine = create_engine(crowded.app_url)
    with Session(engine) as session:
        yield session
    engine.dispose()


def scans(node: dict[str, Any]) -> Iterator[dict[str, Any]]:
    if "Scan" in node["Node Type"]:
        yield node
    for child in node.get("Plans", ()):
        yield from scans(child)


def explained(session: Session, run: Any) -> list[dict[str, Any]]:
    """Runs a read and returns the scans in the plan of its first statement."""
    sent: list[tuple[str, Any]] = []
    connection = session.connection()

    def keep(_c: Any, _u: Any, statement: str, parameters: Any, *_: Any) -> None:
        sent.append((statement, parameters))

    event.listen(connection, "before_cursor_execute", keep)
    found = run()
    event.remove(connection, "before_cursor_execute", keep)
    statement, parameters = sent[0]
    cursor = connection.connection.cursor()
    cursor.execute(f"EXPLAIN (ANALYZE, FORMAT JSON) {statement}", parameters)
    (answer,) = cursor.fetchone()
    plan = answer if isinstance(answer, list) else json.loads(answer)
    assert found.items, "a plan for nothing proves nothing"
    return list(scans(plan[0]["Plan"]))


def touched(node: dict[str, Any]) -> int:
    removed = node.get("Rows Removed by Filter", 0) + node.get("Rows Removed by Index Recheck", 0)
    return int((node["Actual Rows"] + removed) * node["Actual Loops"])


def require_narrow(found: list[dict[str, Any]], most: int) -> None:
    """Two index results may be combined before the table is read. Neither may be longer than one
    seller's records."""
    assert found
    for node in found:
        assert node["Node Type"] != "Seq Scan", node
        limit = EACH if node["Node Type"] == "Bitmap Index Scan" else most
        assert touched(node) <= limit, node


def queries_of(session: Session) -> ParcelQueries:
    return ParcelQueries(
        session,
        ParcelPolicy(),
        FakeLocations(),
        FakeParties(),
        FakePayments(),
        NobodyObjects(),
        country="KE",
        attempt_limit=3,
    )


FILTERS = {
    "nothing": (ParcelFilter(), 30),
    "status": (ParcelFilter(statuses=["AT_HUB"]), 60),
    "two statuses": (ParcelFilter(statuses=["AT_HUB", "READY"]), 300),
    "destination": (ParcelFilter(destination_kinds=["LOCKER"]), 60),
    "needs attention": (ParcelFilter(needs_attention=True), 60),
    "dates": (
        ParcelFilter(
            booked_from=START + timedelta(days=5), booked_before=START + timedelta(days=9)
        ),
        60,
    ),
    "tracking number": (ParcelFilter(search="T4003"), 5),
    "phone": (ParcelFilter(search="0731699757"), 5),
    "last four digits": (ParcelFilter(search="9757"), 60),
    "name": (ParcelFilter(search="person4003"), 60),
    "start of a name": (ParcelFilter(search="person400"), 200),
    "whole name": (ParcelFilter(search="person4003 family"), 60),
}


@pytest.mark.parametrize("name", FILTERS)
def test_the_common_filters_read_only_what_they_show(
    session: Session, monkeypatch: pytest.MonkeyPatch, name: str
) -> None:
    wanted, most = FILTERS[name]
    if name == "tracking number":
        monkeypatch.setattr("app.features.parcels.queries.parse_tracking_number", lambda text: text)
    queries = queries_of(session)
    found = explained(session, lambda: queries.page(ACTOR, wanted, PageRequest()))

    require_narrow(found, most)


STAFF_FILTERS = {
    "nothing": (ParcelFilter(), 30),
    "status": (ParcelFilter(statuses=["AT_HUB"]), 600),
    "rare and old status": (ParcelFilter(statuses=["IN_TRANSIT"]), 60),
    "destination": (ParcelFilter(destination_kinds=["LOCKER"]), 600),
    "phone": (ParcelFilter(search="0731699757"), 5),
    "last four digits": (ParcelFilter(search="9757"), 60),
    "name": (ParcelFilter(search="person4003"), 60),
}


@pytest.mark.parametrize("name", STAFF_FILTERS)
def test_staff_who_see_every_seller_do_not_read_the_whole_table(
    session: Session, name: str
) -> None:
    wanted, most = STAFF_FILTERS[name]
    queries = queries_of(session)
    found = explained(session, lambda: queries.page(STAFF, wanted, PageRequest()))

    require_narrow(found, most)


def test_a_late_page_costs_as_much_as_the_first(session: Session) -> None:
    queries = queries_of(session)
    late = Cursor(START + timedelta(days=2), uuid4()).encode()
    found = explained(
        session, lambda: queries.page(ACTOR, ParcelFilter(), PageRequest(cursor=late))
    )

    assert [node["Node Type"] for node in found] == ["Index Scan"]
    assert touched(found[0]) <= 30


@pytest.mark.parametrize(("search", "most"), [(None, 30), ("0700004003", 5), ("person4003", 60)])
def test_saved_recipients_use_their_indexes(
    session: Session, search: str | None, most: int
) -> None:
    queries = RecipientQueries(session, ParcelPolicy(), country="KE")
    found = explained(session, lambda: queries.page(ACTOR, search, PageRequest()))

    require_narrow(found, most)
