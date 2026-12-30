import secrets
import subprocess
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from devdb.cluster import POSTGRES_BIN, Cluster, Passwords

PORT = 54390

CLEAN_UP = 'cat >/dev/null; "$1" -D "$2/data" -m immediate -w stop; rm -rf "$2"'


@contextmanager
def throwaway_cluster() -> Iterator[Cluster]:
    """A private cluster that disappears with this process, even if the process is killed.

    The cleaner waits on a pipe that only this process holds open, so it runs when the block
    ends or when the process dies.
    """
    root = Path(tempfile.mkdtemp(prefix="el-pg-"))
    cleaner = subprocess.Popen(  # noqa: S603
        ["/bin/sh", "-c", CLEAN_UP, "sh", str(POSTGRES_BIN / "pg_ctl"), str(root)],
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )
    try:
        cluster = Cluster(
            data_dir=root / "data",
            port=PORT,
            passwords=Passwords(*(secrets.token_urlsafe(16) for _ in range(3))),
            socket_dir=root,
            durable=False,
        )
        cluster.initialise()
        cluster.start()
        yield cluster
    finally:
        cleaner.communicate(timeout=60)
