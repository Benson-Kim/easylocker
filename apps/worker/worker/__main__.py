import argparse
import signal
import sys
import threading
from collections.abc import Sequence
from types import FrameType

from app.consumers import CONSUMERS
from app.jobs import JOBS
from app.shared.clock import SystemClock
from app.shared.consumers import Consumers, Lane
from app.shared.engine import build_engine, build_sessions
from app.shared.logs import configure_logging
from app.shared.settings import DatabaseSettings
from app.shared.uow import Transactions
from worker.runner import Runner, connections_for


def chosen_lanes(arguments: Sequence[str]) -> list[Lane]:
    parser = argparse.ArgumentParser(prog="python -m worker")
    parser.add_argument(
        "--lanes",
        nargs="+",
        choices=[lane.value for lane in Lane],
        default=[lane.value for lane in Lane],
        help="deliver only these lanes (default: all)",
    )
    names = parser.parse_args(arguments).lanes
    return [lane for lane in Lane if lane.value in names]


def main(arguments: Sequence[str], consumers: Consumers = CONSUMERS) -> None:
    lanes = chosen_lanes(arguments)
    configure_logging()
    consumers.prepare(lanes)
    stop = threading.Event()

    def request_stop(signum: int, frame: FrameType | None) -> None:
        stop.set()

    signal.signal(signal.SIGTERM, request_stop)
    signal.signal(signal.SIGINT, request_stop)
    engine = build_engine(
        str(DatabaseSettings().database_url), pool_size=connections_for(lanes), max_overflow=0
    )
    transactions = Transactions(build_sessions(engine), consumers)
    try:
        Runner(transactions, consumers, SystemClock(), lanes=lanes, jobs=JOBS).run(stop)
    finally:
        engine.dispose()


if __name__ == "__main__":
    main(sys.argv[1:])
