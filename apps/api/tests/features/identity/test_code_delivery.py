from datetime import timedelta

import pytest
from devdb.identity import ADMIN_PHONE, Service, done

from app.features.identity.consumers import (
    CodeDelivery,
    NoCodeSender,
    delivery_from_settings,
    sign_in_code_consumer,
)
from app.shared.consumers import Consumers, Lane
from app.shared.uow import Transactions
from worker.delivery import LaneWorker


class Unreliable:
    def __init__(self, inner, failures: int) -> None:
        self.inner, self.failures, self.tried = inner, failures, []

    def send(self, message, **options) -> None:
        self.tried.append(message.code.reveal())
        if self.failures:
            self.failures -= 1
            raise ConnectionError("the provider is down")
        self.inner.send(message, **options)


def worker(service: Service, sender) -> LaneWorker:
    tools = CodeDelivery(service.identity.codes, sender)
    consumers = Consumers([sign_in_code_consumer(lambda: tools)])
    transactions = Transactions(service.kernel.transactions.sessions, consumers)
    return LaneWorker(transactions, consumers, service.clock, lane=Lane.CODE)


def test_the_event_carries_no_code_and_no_number(service, query) -> None:
    done(service.request_code(ADMIN_PHONE))
    ((payload,),) = query("SELECT payload FROM outbox")
    assert set(payload) == {"requested_at"}
    assert query("SELECT count(*) FROM login_code") == [(0,)]


def test_a_failed_delivery_is_tried_again_with_a_new_code(service, member, query) -> None:
    done(service.request_code(member.phone))
    sender = Unreliable(service.phone, failures=1)
    deliveries = worker(service, sender)
    assert deliveries.deliver_next()
    service.clock.advance(timedelta(minutes=1))
    assert deliveries.deliver_next()
    assert len(sender.tried) == 2
    assert query("SELECT count(*) FROM login_code WHERE consumed_at IS NULL") == [(1,)]
    done(service.try_code(member.phone, service.phone.code))


def test_a_code_nobody_waits_for_is_not_sent(service, query) -> None:
    done(service.request_code(ADMIN_PHONE))
    service.clock.advance(timedelta(minutes=10))
    worker(service, service.phone).deliver_next()
    assert service.phone.sent == []
    assert query("SELECT count(*) FROM login_code") == [(0,)]


@pytest.mark.parametrize("environment", ["ci", "staging", "production"])
def test_a_worker_without_a_provider_does_not_start_its_code_lane(monkeypatch, environment) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://app:x@localhost/x")
    monkeypatch.setenv("LOGIN_CODE_KEYS", f"1:{'c' * 32}")
    monkeypatch.setenv("GRANT_CODE_KEYS", f"1:{'g' * 32}")
    monkeypatch.setenv("ENVIRONMENT", environment)
    delivery_from_settings.cache_clear()
    consumers = Consumers([sign_in_code_consumer()])
    with pytest.raises(NoCodeSender, match=environment):
        consumers.prepare([Lane.CODE])
    consumers.prepare([Lane.MESSAGE])
