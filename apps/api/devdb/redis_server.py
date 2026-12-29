import shutil
import subprocess
import time
from collections.abc import Callable, Iterator

import pytest
from redis import Redis
from redis.exceptions import RedisError

from app.shared.rate_limits import connect


@pytest.fixture
def redis_server(
    tmp_path_factory: pytest.TempPathFactory,
) -> Iterator[tuple[Redis, Callable[[], None], Callable[[], None]]]:
    """A private server on a unix socket. It has no port, so it cannot meet another Redis."""
    program = shutil.which("redis-server")
    if program is None:
        pytest.skip("redis-server is not installed")
    folder = tmp_path_factory.mktemp("r")
    address = folder / "r.sock"
    running: list[subprocess.Popen[bytes]] = []

    def start() -> None:
        running.append(
            subprocess.Popen(  # noqa: S603
                [
                    program,
                    "--port",
                    "0",
                    "--unixsocket",
                    str(address),
                    "--save",
                    "",
                    "--dir",
                    folder,
                ],
                stdout=subprocess.DEVNULL,
            )
        )
        redis = connect(f"unix://{address}")
        ends = time.monotonic() + 10
        while True:
            try:
                redis.ping()
                return
            except RedisError:
                if time.monotonic() > ends:
                    raise
                time.sleep(0.02)

    def stop() -> None:
        running[-1].terminate()
        running[-1].wait(10)

    start()
    yield connect(f"unix://{address}"), start, stop
    if running[-1].poll() is None:
        stop()
