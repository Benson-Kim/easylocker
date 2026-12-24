from uuid import uuid4

import pytest
from devdb.deliveries import Recorder, consumer

from app.shared.access import Access, Giver, Permission
from app.shared.consumers import Consumers, Lane
from app.shared.errors import MissingPermission
from app.shared.http.client_address import client_address
from app.shared.keys import KeyRing
from app.shared.network import ClientAddress
from app.shared.request_context import Actor
from app.shared.scope import Scope

READ, UPDATE = Permission.PARCELS_READ, Permission.ORGANISATIONS_UPDATE
GIVER = Giver("seller_admin", "A seller administrator")


def test_a_permission_reaches_the_actors_own_organisation() -> None:
    organisation_id = uuid4()
    actor = Actor.person(uuid4(), organisation_id, access=Access(own=frozenset({READ})))
    assert actor.scope_for(READ) == Scope.organisation(organisation_id)


def test_a_permission_held_everywhere_wins() -> None:
    access = Access(own=frozenset({READ}), everywhere=frozenset({READ}))
    assert Actor.person(uuid4(), uuid4(), access=access).scope_for(READ).everything


def test_a_missing_permission_names_who_can_give_it() -> None:
    actor = Actor.person(uuid4(), uuid4(), access=Access(own=frozenset({READ}), giver=GIVER))
    with pytest.raises(MissingPermission) as refused:
        actor.scope_for(UPDATE)
    assert refused.value.giver == GIVER


@pytest.mark.parametrize(
    "actor",
    [
        Actor.anonymous(),
        Actor.provider("mpesa"),
        Actor.device(uuid4(), uuid4()),
        Actor.person(uuid4(), uuid4()),
        Actor.person(uuid4(), None, access=Access(own=frozenset({READ}))),
    ],
)
def test_an_actor_without_access_reaches_nothing(actor) -> None:
    with pytest.raises(MissingPermission):
        actor.scope_for(READ)


def test_the_system_reaches_what_it_acts_for() -> None:
    organisation_id = uuid4()
    assert Actor.system().scope_for(READ).everything
    assert Actor.system(organisation_id).scope_for(READ) == Scope.organisation(organisation_id)


def test_a_key_ring_starts_with_the_newest_key() -> None:
    ring = KeyRing.parse(f"3:{'c' * 32}, 1:{'a' * 32}")
    assert ring.current == 3
    assert ring.keys == {3: b"c" * 32, 1: b"a" * 32}
    assert "ccc" not in repr(ring)


@pytest.mark.parametrize(
    "value",
    [
        "",
        "a" * 32,
        f"0:{'a' * 32}",
        f"1:{'a' * 31}",
        f"1:CHANGE_ME{'a' * 32}",
        f"1:{'a' * 32},1:{'b' * 32}",
    ],
)
def test_an_unusable_key_ring_is_refused_without_showing_it(value) -> None:
    with pytest.raises(ValueError, match="key") as refused:
        KeyRing.parse(value)
    assert "aaaa" not in str(refused.value)


class Sent:
    def __init__(self, host: str | None) -> None:
        self.client = type("Client", (), {"host": host})() if host is not None else None


@pytest.mark.parametrize(
    ("host", "value", "neighbourhood"),
    [
        ("203.0.113.9", "203.0.113.9", "203.0.113.9"),
        ("::ffff:203.0.113.9", "203.0.113.9", "203.0.113.9"),
        ("2001:db8:1:2:3:4:5:6", "2001:db8:1:2:3:4:5:6", "2001:db8:1:2::/64"),
        ("fe80::1%eth0", "fe80::1", "fe80::/64"),
        ("testclient", None, "unknown"),
        (None, None, "unknown"),
    ],
)
def test_attempts_are_counted_by_subscriber(host, value, neighbourhood) -> None:
    address = client_address(Sent(host))
    assert address == ClientAddress(value)
    assert address.neighbourhood == neighbourhood


def test_consumers_prepare_only_for_the_lanes_that_run() -> None:
    prepared = []
    consumers = Consumers(
        consumer(
            Recorder(), name=lane.value, lane=lane, prepare=lambda lane=lane: prepared.append(lane)
        )
        for lane in (Lane.CODE, Lane.BULK)
    )
    consumers.prepare([Lane.CODE, Lane.DEFAULT])
    assert prepared == [Lane.CODE]
