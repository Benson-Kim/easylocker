import signal
import threading
from types import FrameType

from sqlalchemy.orm import sessionmaker

from app.shared.clock import SystemClock
from app.shared.engine import build_engine
from app.shared.logs import configure_logging
from app.shared.settings import DatabaseSettings
from worker.delivery import OutboxWorker
from worker.handlers import HANDLERS


def main() -> None:
    configure_logging()
    stop = threading.Event()

    def request_stop(signum: int, frame: FrameType | None) -> None:
        stop.set()

    signal.signal(signal.SIGTERM, request_stop)
    signal.signal(signal.SIGINT, request_stop)
    engine = build_engine(str(DatabaseSettings().database_url), pool_size=2, max_overflow=0)
    try:
        OutboxWorker(sessionmaker(engine), HANDLERS, SystemClock()).run(stop)
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
