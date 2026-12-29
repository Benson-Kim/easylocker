"""A server that really runs, for the field app's own test: the application on a database that
disappears, and a second address that moves the clock and plays everybody else.

`python -m devdb.stage` serves until it is stopped. With a command behind it, it runs that command
from the root of the repository and ends with its answer. Both addresses are of this machine only.
"""

import logging
import os
import signal
import subprocess
import sys
import threading
import time
from collections.abc import Callable, Iterator, Mapping
from contextlib import contextmanager
from datetime import timedelta
from socket import AF_INET, SOCK_STREAM, socket
from typing import Any
from uuid import UUID

import uvicorn
from fastapi import FastAPI, HTTPException

from app.shared.settings import REPOSITORY_ROOT
from devdb import schema
from devdb.buyers import Browser
from devdb.clock import FrozenClock
from devdb.cluster import OWNER
from devdb.fixtures import Database
from devdb.identity import Person, done
from devdb.market import WESTLANDS, Trip, opened_market, opened_trip
from devdb.post import Post
from devdb.road import Holding
from devdb.throwaway import throwaway_cluster
from device_sim.payloads import HolderRef

THE_BUYERS_PHONE = "5678"
SERVER, STEPS = "FIELD_REAL_SERVER", "FIELD_REAL_STEPS"
LOOPBACK = "127.0.0.1"

Body = Mapping[str, Any]
Step = Callable[[Body], dict[str, Any]]

MAKE_POINT_HOST = (
    "WITH moved AS (UPDATE organisation SET kind = 'point_host' WHERE id = %s RETURNING id)"
    " UPDATE organisation_member SET organisation_kind = 'point_host',"
    " role_id = (SELECT id FROM role WHERE key = 'point_staff')"
    " WHERE organisation_id = (SELECT id FROM moved)"
)
WHAT_CAME = (
    "SELECT e.kind, o.applied_state, o.reason, e.payload FROM device_event e"
    " JOIN device_event_outcome o ON o.device_event_id = e.id ORDER BY e.receipt_order"
)


class Stage:
    """What the test asks for by name. The people on it use the same addresses as everyone."""

    def __init__(self, trip: Trip, database: Database) -> None:
        self.trip = trip
        self._database = database
        self._desk = trip.road.desk(trip.last_hub)
        self._post = Post(trip.market.service, trip.road.inbox)
        trip.road.deliver_through(self._post.consumers)
        trip.market.set("messages.support_phone", "0712 000 999")
        trip.market.set("sellers.parcels_per_day", 100)
        self._pages: dict[str, Browser] = {}
        self._corner = trip.point, trip.shop
        self._rider: HolderRef | None = None
        self._shop: tuple[Person, str] | None = None
        self._one_at_a_time = threading.RLock()
        self._steps: dict[str, Step] = {
            "now": lambda _: {"ms": self.trip.road.now_ms()},
            "advance": self._advance,
            "phone": self._phone_of_a_rider,
            "code": self._last_code,
            "ready": self._parcel_for_the_rider,
            "desk_takes": self._desk_takes,
            "shop": self._phone_of_a_shop,
            "for_shop": self._parcel_for_the_shop,
            "list": self._list_of_the_shop,
            "status": lambda body: self._parcel(body["parcel"]),
            "tries": self._tries,
            "visits": lambda body: self._seen_by_support("visits", body),
            "cases": lambda body: self._seen_by_support("custody-exceptions", body),
            "reports": lambda body: self._seen_by_support("counter-reports", body),
            "events": self._events,
            "texts": self._texts,
            "page": self._page_of_the_buyer,
            "waiting": self._parcel_that_waits,
            "shop_refuses": self._shop_refuses,
            "seller_answers": self._seller_answers,
            "seller_sees_report": self._seller_sees_report,
            "support_reads_report": self._support_reads_report,
            "support_says": self._support_says,
            "last_text": self._last_text,
        }

    def play(self, name: str, body: Body) -> dict[str, Any]:
        if name not in self._steps:
            raise HTTPException(404, f"There is no step {name}.")
        with self._one_at_a_time:
            try:
                return self._steps[name](body)
            except Exception as error:
                raise HTTPException(500, repr(error)) from error

    @property
    def app(self) -> FastAPI:
        steps = FastAPI(openapi_url=None)
        steps.post("/{name}")(self.play)
        return steps

    def _advance(self, body: Body) -> dict[str, Any]:
        self.trip.clock.advance(timedelta(minutes=body["minutes"]))
        return {}

    def _phone_of_a_rider(self, _: Body) -> dict[str, Any]:
        self.trip.sign_staff_in()
        market = self.trip.market
        rider = market.service.join(market.admin, "rider", name="Asha Wanjiru")
        self._rider = HolderRef(kind="RIDER", id=rider.session()["person"]["id"])
        return {"phone": rider.phone}

    def _last_code(self, _: Body) -> dict[str, Any]:
        service = self.trip.market.service
        service.deliver_codes()
        return {"code": service.phone.code}

    def _parcel_for_the_rider(self, _: Body) -> dict[str, Any]:
        """At the last hub, and given to the rider of `phone`. Their own phone takes it."""
        rider, road = self._known_rider(), self.trip.road
        parcel = self._at_last_hub(self.trip.book_to_door())
        self._desk.take(parcel, self.trip.rider.holder)
        self._desk.sync()
        road.work()
        road.assign(parcel, Holding(rider))
        return self._about(parcel, rider) | {"hub": self.trip.last_hub}

    def _desk_takes(self, body: Body) -> dict[str, Any]:
        self._desk.take(body["parcel"], self._known_rider())
        return {"results": self._desk.sync()}

    def _phone_of_a_shop(self, _: Body) -> dict[str, Any]:
        """Nobody can register a shop that is host to a place through HTTP yet."""
        self.trip.sign_staff_in()
        market = self.trip.market
        keeper = market.seller("Duka la Kona")
        with self._database.cluster.connect_admin(self._database.name) as connection:
            connection.execute(MAKE_POINT_HOST, (UUID(keeper.organisation_id),))
        place = market.place(
            area=WESTLANDS, name="Duka la Kona", host_organisation_id=keeper.organisation_id
        )
        self.trip.point, self._shop = place, (keeper, place)
        return {"phone": keeper.phone, "place": place}

    def _parcel_for_the_shop(self, _: Body) -> dict[str, Any]:
        self.trip.sign_staff_in()
        parcel = self._at_last_hub(self.trip.book())
        return self._about(parcel, self.trip.rider.holder)

    def _list_of_the_shop(self, body: Body) -> dict[str, Any]:
        if self._shop is None:
            raise LookupError("ask for `shop` first")
        keeper, place = self._shop
        signed_in = self.trip.market.service.sign_in_again(keeper)
        listed: dict[str, Any] = done(
            signed_in.get(f"/locations/{place}/parcels?place={body['place']}")
        )
        return listed

    def _tries(self, body: Body) -> dict[str, Any]:
        parcel = self._parcel(body["parcel"])
        return {"tries": [parcel["failed_attempts"], parcel["uncounted_visits"]]}

    def _texts(self, _: Body) -> dict[str, Any]:
        """What the buyer's phone received so far. The network says that all of it arrived."""
        self._post.work()
        self._post.arrive()
        return {"texts": self._post.to(THE_BUYERS_PHONE)}

    def _parcel_that_waits(self, body: Body) -> dict[str, Any]:
        """At the first shop, for its buyer, booked as `body` says."""
        self.trip.sign_staff_in()
        elsewhere = self.trip.point, self.trip.shop
        self.trip.point, self.trip.shop = self._corner
        try:
            self._set_payee(body.get("payee"))
            parcel = self.trip.at_point(self.trip.book(**body.get("booking", {})))
        finally:
            self.trip.point, self.trip.shop = elsewhere
        self._post.arrive()
        return {"parcel": parcel, "number": self._parcel(parcel)["tracking_number"]}

    def _set_payee(self, payee: Body | None) -> None:
        if payee is not None:
            path = "/pay-on-delivery/till"
            version = done(self._seller().get(path))["version"]
            done(self._seller().send("PUT", path, {"version": version, **payee}))

    def _seller(self) -> Person:
        self.trip.seller = self.trip.market.service.sign_in_again(self.trip.seller)
        return self.trip.seller

    def _shop_refuses(self, body: Body) -> dict[str, Any]:
        """One person at the shop writes it down."""
        _, shop = self._corner
        fields = {"parcel_id": body["parcel"], "reason": "NOT_ORDERED"}
        shop.device.record_unchecked("RECIPIENT_REFUSED", fields)
        return {"results": shop.sync()}

    def _seller_answers(self, body: Body) -> dict[str, Any]:
        self._seller()
        answer: dict[str, Any] = done(self.trip.answer(body["parcel"], body["answer"]))
        return answer

    def _supporter(self) -> Person:
        """Another person each time, as after a change of shift."""
        self.trip.sign_staff_in()
        return self.trip.support()

    def _support_reads_report(self, body: Body) -> dict[str, Any]:
        """With the photos of the last thing the buyer wrote."""
        support = self._supporter()
        [found] = done(support.get(f"/cases?status=open&parcel_id={body['parcel']}"))["items"]
        case: dict[str, Any] = done(support.get(f"/cases/{found['id']}"))
        photos = f"/cases/{case['id']}/photos"
        shown = [
            done(support.get(f"{photos}/{one['id']}")) for one in case["entries"][-1]["photos"]
        ]
        return {**case, "photos": shown}

    def _support_says(self, body: Body) -> dict[str, Any]:
        """`step` is question or answer."""
        support, case = self._supporter(), body["case"]
        path = f"/cases/{case['id']}/{body['step']}"
        sent = {"version": case["version"], "text": body["text"]}
        said: dict[str, Any] = done(support.send("POST", path, sent))
        return said

    def _seller_sees_report(self, body: Body) -> dict[str, Any]:
        seen: dict[str, Any] = done(self._seller().get(f"/parcels/{body['parcel']}/case"))
        return seen

    def _last_text(self, body: Body) -> dict[str, Any]:
        texts = self._texts(body)["texts"]
        return {"text": next(text for text in reversed(texts) if body["words"] in text)}

    def _page_of_the_buyer(self, body: Body) -> dict[str, Any]:
        """One request of the buyer's browser, which gave the number and the digits."""
        parcel = body["parcel"]
        if parcel not in self._pages:
            page = Browser(self.trip.market.service.client)
            done(page.open(self._parcel(parcel)["tracking_number"], THE_BUYERS_PHONE))
            self._pages[parcel] = page
        answer = self._pages[parcel].send(body["method"], body["path"], body.get("send"))
        shown: dict[str, Any] = done(answer)
        return shown

    def _seen_by_support(self, what: str, body: Body) -> dict[str, Any]:
        self.trip.sign_staff_in()
        found: dict[str, Any] = done(self.trip.support().get(f"/{what}?parcel_id={body['parcel']}"))
        return found

    def _events(self, _: Body) -> dict[str, Any]:
        with self._database.cluster.connect_admin(self._database.name) as connection:
            rows = connection.execute(WHAT_CAME).fetchall()
        return {"rows": [[str(cell) for cell in row] for row in rows]}

    def _at_last_hub(self, parcel: str) -> str:
        """With the rider of the road, who came from the first hub."""
        self.trip.at_hub(parcel)
        self.trip.rider.take(parcel, self.trip.hub_desk.holder)
        self.trip.rider.sync()
        return parcel

    def _about(self, parcel: str, rider: HolderRef) -> dict[str, Any]:
        number = self._parcel(parcel)["tracking_number"]
        return {"parcel": parcel, "rider": rider.id, "number": number}

    def _parcel(self, parcel: str) -> dict[str, Any]:
        found: dict[str, Any] = self.trip.road.parcel(parcel)
        return found

    def _known_rider(self) -> HolderRef:
        if self._rider is None:
            raise LookupError("ask for `phone` first")
        return self._rider


@contextmanager
def serving(app: FastAPI) -> Iterator[str]:
    with socket(AF_INET, SOCK_STREAM) as listener:
        listener.bind((LOOPBACK, 0))
        server = uvicorn.Server(
            uvicorn.Config(app, lifespan="off", log_level="warning", timeout_graceful_shutdown=1)
        )
        thread = threading.Thread(target=server.run, args=([listener],), daemon=True)
        thread.start()
        while not server.started:
            if not thread.is_alive():
                raise RuntimeError("the server did not start")
            time.sleep(0.01)
        try:
            yield f"http://localhost:{listener.getsockname()[1]}"
        finally:
            server.should_exit = True
            thread.join(timeout=10)


@contextmanager
def staged(database: Database) -> Iterator[dict[str, str]]:
    """The two addresses, by the names under which the app's test looks for them."""
    with opened_market(database, FrozenClock()) as market:
        stage = Stage(opened_trip(market), database)
        with serving(market.service.app) as server, serving(stage.app) as steps:
            yield {SERVER: server, STEPS: steps}


def main(command: list[str]) -> int:
    logging.disable(logging.INFO)
    with throwaway_cluster() as cluster:
        cluster.create_database("stage")
        schema.upgrade(cluster.url(OWNER, "stage"))
        with staged(Database(cluster, "stage")) as addresses:
            for name, address in addresses.items():
                print(f"{name}={address}", flush=True)
            if command:
                environment = {**os.environ, **addresses}
                return subprocess.run(  # noqa: S603
                    command, cwd=REPOSITORY_ROOT, env=environment, check=False
                ).returncode
            told_to_stop = threading.Event()
            for sign in (signal.SIGINT, signal.SIGTERM):
                signal.signal(sign, lambda *_: told_to_stop.set())
            told_to_stop.wait()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
