"""Guessing is bounded, and nobody can shut someone else out by guessing."""

from datetime import timedelta

import pytest
from devdb.identity import ADMIN_EMAIL, ADMIN_PHONE, GOOD_PASSWORD, done, refusal

from app.features.identity.commands.throttle import Quota, SignInThrottle
from app.features.identity.domain import limits, login_code
from app.features.identity.domain.limits import Limit
from app.shared.errors import TooManyRequests

HOME, NEW_PLACE = "203.0.113.7", "192.0.2.44"
REFUSED = (401, "sign_in_failed")
LIMITED = (429, "too_many_requests")


def stranger(service, number: int):
    return service.at(f"198.51.100.{number}")


def wrong(code: str) -> str:
    return f"{(int(code) + 1) % 1_000_000:06d}"


@pytest.fixture
def home(service, member):
    """The place the member signed in from before."""
    place = service.at(HOME)
    done(place.try_password(member.email, GOOD_PASSWORD))
    service.count_everything()
    return service.at(HOME)


@pytest.fixture
def wrong_tries(query):
    return lambda: query("SELECT coalesce(sum(attempts), 0) FROM login_code")[0][0]


def test_guessing_in_every_window_does_not_keep_the_owner_out(service, home, member) -> None:
    for _ in range(8):
        for number in (1, 2):
            attacker = stranger(service, number)
            for _ in range(10):
                attacker.try_code(member.phone, "000000")
                attacker.try_password(member.email, "wrong")
        done(home.try_password(member.email, GOOD_PASSWORD))
        done(home.try_code(member.phone, home.code_for(member.phone)))
        service.clock.advance(timedelta(minutes=15))


def test_guesses_from_one_address_do_not_refuse_the_owner_at_a_new_one(
    service, home, member
) -> None:
    for _ in range(100):
        stranger(service, 1).try_password(member.email, "wrong")
        stranger(service, 1).try_code(member.phone, "000000")
        service.clock.advance(timedelta(seconds=30))
    elsewhere = service.at(NEW_PLACE)
    done(elsewhere.try_password(member.email, GOOD_PASSWORD))
    done(elsewhere.try_code(member.phone, elsewhere.code_for(member.phone)))


def test_strangers_asking_for_codes_do_not_stop_the_owner_asking(service, home, member) -> None:
    for number in range(40):
        stranger(service, number).request_code(member.phone)
    assert refusal(service.at(NEW_PLACE).request_code(member.phone)) == LIMITED
    done(home.try_code(member.phone, home.code_for(member.phone)))


def test_guesses_from_many_addresses_are_slowed_together(service, home, member) -> None:
    answers = [
        stranger(service, number).try_password(member.email, "wrong").status_code
        for number in range(60)
    ]
    assert answers == [401] * 40 + [429] * 20
    unknown = [
        stranger(service, number).try_password("nobody@example.test", "wrong").status_code
        for number in range(60)
    ]
    assert unknown == answers
    done(home.try_password(member.email, GOOD_PASSWORD))
    service.clock.advance(timedelta(hours=1))
    done(service.at(NEW_PLACE).try_password(member.email, GOOD_PASSWORD))


def test_the_wait_grows_for_whoever_keeps_guessing(service, member) -> None:
    service.count_everything()
    attacker, longest = stranger(service, 1), []
    for _ in range(25):
        answer = attacker.try_password(member.email, "wrong")
        if answer.status_code == 429:
            wait = int(answer.headers["Retry-After"])
            service.clock.advance(timedelta(seconds=wait))
            if not longest or wait > longest[-1]:
                longest.append(wait)
    assert longest[0] == 60
    assert len(longest) == 3
    assert longest[-1] > 30 * 60


def test_a_wrong_code_counts_only_when_a_code_was_waiting(service, member, wrong_tries) -> None:
    before = wrong_tries()
    for _ in range(12):
        assert refusal(service.try_code(member.phone, "000000")) == REFUSED
    assert wrong_tries() == before


def use_up_a_day_of_guesses(service, phone: str) -> None:
    """Strangers with an address for every guess, who find a new code waiting each time."""
    for round_ in range(12):
        code = service.code_for(phone)
        for guess in range(5):
            guesser = stranger(service, round_ * 5 + guess)
            assert refusal(guesser.try_code(phone, wrong(code))) == REFUSED
        service.clock.advance(timedelta(hours=1))


def test_wrong_codes_for_one_account_are_bounded_over_a_day(service, member, wrong_tries) -> None:
    done(service.at(HOME).try_password(member.email, GOOD_PASSWORD))
    use_up_a_day_of_guesses(service, member.phone)
    assert wrong_tries() == 30

    code = service.code_for(member.phone)
    assert refusal(service.at(NEW_PLACE).try_code(member.phone, code)) == REFUSED
    done(service.at(NEW_PLACE).try_password(member.email, GOOD_PASSWORD))
    done(service.at(HOME).try_code(member.phone, code))


def test_even_a_known_place_stops_at_a_total(service, member, wrong_tries) -> None:
    done(service.at(HOME).try_password(member.email, GOOD_PASSWORD))
    use_up_a_day_of_guesses(service, member.phone)
    for _ in range(3):
        code = service.code_for(member.phone)
        for _ in range(5):
            service.at(HOME).try_code(member.phone, wrong(code))
    assert wrong_tries() == 40
    code = service.code_for(member.phone)
    assert refusal(service.at(HOME).try_code(member.phone, code)) == REFUSED
    service.clock.advance(timedelta(days=1))
    done(service.at(NEW_PLACE).try_code(member.phone, service.code_for(member.phone)))


def test_strangers_cannot_stop_staff_who_know_their_password(service) -> None:
    use_up_a_day_of_guesses(service, ADMIN_PHONE)
    service.count_everything()
    for number in range(40):
        stranger(service, number).request_code(ADMIN_PHONE)
    service.deliver_codes()
    service.clock.advance(timedelta(seconds=30))
    service.at(NEW_PLACE).sign_in_staff(ADMIN_EMAIL, ADMIN_PHONE)


def test_a_right_password_does_not_bring_codes_without_end(service, query) -> None:
    service.count_everything()
    asked = "SELECT count(*) FROM outbox"
    ((before,),) = query(asked)
    for number in range(12):
        answer = stranger(service, number).try_password(ADMIN_EMAIL, GOOD_PASSWORD)
        assert refusal(answer) == (401, "code_needed")
        service.clock.advance(timedelta(seconds=30))
    assert query(asked) == [(before + 5,)]


class Asked:
    """Refuses one limit, and remembers every limit it was asked about."""

    def __init__(self, refuses: Limit) -> None:
        self.refuses, self.names = refuses, []

    def wait_for(self, limit: Limit, who: str) -> timedelta | None:
        self.names.append(limit.name)
        return timedelta(seconds=1) if limit == self.refuses else None


class NobodyKnown:
    def password_hash(self, email: str) -> None:
        return None

    def signed_in_before(self, contact: str, neighbourhood: str) -> bool:
        return False


@pytest.mark.parametrize(
    ("way", "address", "place"),
    [
        ("password", limits.SIGN_INS_PER_ADDRESS, limits.PASSWORDS_FROM_ONE_PLACE),
        ("code", limits.SIGN_INS_PER_ADDRESS, limits.CODES_TRIED_FROM_ONE_PLACE),
        ("code_request", limits.CODE_REQUESTS_PER_ADDRESS, limits.CODE_REQUESTS_FROM_ONE_PLACE),
    ],
)
def test_whoever_is_refused_uses_up_nothing_of_the_accounts(way, address, place) -> None:
    for refused, asked in ((address, [address]), (place[0], [address, place[0]])):
        limiter = Asked(refused)
        with pytest.raises(TooManyRequests):
            getattr(SignInThrottle(Quota(limiter), NobodyKnown()), way)("someone", HOME)
        assert limiter.names == [limit.name for limit in asked]


def test_the_limits_are_what_the_runbook_says() -> None:
    minute, hour, day = timedelta(minutes=1), timedelta(hours=1), timedelta(days=1)
    values = {
        name: [(limit.count, limit.per) for limit in (value if type(value) is tuple else (value,))]
        for name, value in vars(limits).items()
        if name.isupper()
    }
    assert values == {
        "SIGN_INS_PER_ADDRESS": [(60, 5 * minute)],
        "CODE_REQUESTS_PER_ADDRESS": [(30, 10 * minute)],
        "PASSWORDS_FROM_ONE_PLACE": [(5, minute), (10, 15 * minute), (15, hour)],
        "CODES_TRIED_FROM_ONE_PLACE": [(5, minute), (10, hour), (15, day)],
        "CODE_REQUESTS_FROM_ONE_PLACE": [(1, minute / 2), (3, 5 * minute), (5, hour)],
        "PASSWORDS_FROM_NEW_PLACES": [(40, hour)],
        "CODE_REQUESTS_FROM_NEW_PLACES": [(15, hour)],
        "CODE_REQUESTS_WITH_PASSWORD": [(1, minute / 2), (5, hour)],
        "PASSWORD_CHANGES_PER_PERSON": [(10, day)],
        "INVITATIONS_PER_PERSON": [(50, day)],
        "INVITATIONS_PER_ORGANISATION": [(100, day)],
        "INVITATIONS_BEFORE_APPROVAL": [(10, day)],
        "REGISTRATIONS_PER_PERSON": [(5, day)],
    }
    assert (login_code.MAX_ATTEMPTS, login_code.WRONG_TRIES_A_DAY) == (5, 30)
    assert (10, day) == (login_code.KEPT_FOR_TRUSTED, login_code.COUNTED_FOR)


def test_limits_hold_with_redis_down(limited) -> None:
    allowed = limits.PASSWORDS_FROM_ONE_PLACE[0].when_counting_alone().count
    for email in (ADMIN_EMAIL, "nobody@example.test"):
        for _ in range(allowed):
            assert refusal(limited.try_password(email, "wrong")) == REFUSED
        assert refusal(limited.try_password(email, GOOD_PASSWORD)) == LIMITED


def test_an_address_is_limited_across_accounts_with_redis_down(limited) -> None:
    allowed = limits.SIGN_INS_PER_ADDRESS.when_counting_alone().count
    for number in range(allowed):
        assert refusal(limited.try_code(f"+254713{number:06d}", "000000")) == REFUSED
    assert refusal(limited.try_password(ADMIN_EMAIL, GOOD_PASSWORD)) == LIMITED
    limited.clock.advance(timedelta(minutes=5))
    assert refusal(limited.try_password(ADMIN_EMAIL, GOOD_PASSWORD)) == (401, "code_needed")


def test_code_requests_are_spaced(limited) -> None:
    assert limited.request_code(ADMIN_PHONE).status_code == 202
    soon = limited.request_code("0712 000 001")
    assert refusal(soon) == LIMITED
    assert soon.headers["Retry-After"] == "30"
