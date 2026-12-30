import signal
import subprocess
import sys
import threading
import time
from pathlib import Path
from uuid import uuid4

import pytest
from devdb import cluster as cluster_module
from devdb.cluster import SYSTEM_CLUSTER_PORTS, Cluster, Passwords
from devdb.written import without_random

PASSWORDS = Passwords("a", "o", "p")


@pytest.mark.parametrize("port", sorted(SYSTEM_CLUSTER_PORTS))
def test_system_cluster_ports_are_refused(tmp_path: Path, port: int) -> None:
    with pytest.raises(ValueError, match="system cluster"):
        Cluster(data_dir=tmp_path, port=port, passwords=PASSWORDS)


def test_missing_binaries_are_an_error_that_says_what_to_do(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(cluster_module, "POSTGRES_BIN", tmp_path / "nowhere")
    cluster = Cluster(data_dir=tmp_path / "data", port=54390, passwords=PASSWORDS)

    with pytest.raises(RuntimeError, match="Install PostgreSQL 19"):
        cluster.initialise()


def test_a_socket_path_that_is_too_long_is_explained(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="shorten TMPDIR"):
        Cluster(
            data_dir=tmp_path, port=54390, passwords=PASSWORDS, socket_dir=tmp_path / ("x" * 100)
        )


def test_the_test_database_is_private_whatever_the_environment_says(database) -> None:
    assert database.cluster.socket_dir is not None
    assert "127.0.0.1" not in database.cluster.host
    sources = Path(cluster_module.__file__).parent
    for name in ("cluster.py", "fixtures.py", "throwaway.py"):
        assert "DATABASE_URL" not in (sources / name).read_text()


ABANDONED = """
import time
from devdb.throwaway import throwaway_cluster

with throwaway_cluster() as cluster:
    print(cluster.socket_dir, flush=True)
    time.sleep(120)
"""


@pytest.mark.parametrize("ending", [signal.SIGTERM, signal.SIGKILL])
def test_a_killed_test_run_leaves_no_server_behind(ending: signal.Signals) -> None:
    process = subprocess.Popen(  # noqa: S603
        [sys.executable, "-c", ABANDONED], stdout=subprocess.PIPE, text=True
    )
    give_up = threading.Timer(100, process.kill)
    give_up.start()
    try:
        root = Path(process.stdout.readline().strip())
        assert root.name.startswith("el-pg-")
        server = int((root / "data" / "postmaster.pid").read_text().splitlines()[0])
    finally:
        give_up.cancel()
        process.send_signal(ending)
        process.communicate(timeout=10)

    deadline = time.monotonic() + 30
    while time.monotonic() < deadline and (root.exists() or Path(f"/proc/{server}").exists()):
        time.sleep(0.1)
    assert not root.exists()
    assert not Path(f"/proc/{server}").exists()


def test_only_what_is_random_is_left_out_of_a_text() -> None:
    ids = f"{uuid4()} {uuid4().hex} \\x{'5678' * 16} 8844575678494 10:00:00.567812+00:00"
    assert "5678" not in without_random(ids)
    for told in ("+254712345678", "0712345678", "code 5678", "a5678b", "482915678", "5678."):
        assert told in without_random(f"{ids} {told}, {ids}")
