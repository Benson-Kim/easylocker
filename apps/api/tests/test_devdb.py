from pathlib import Path

import pytest
from devdb import cluster as cluster_module
from devdb.cluster import SYSTEM_CLUSTER_PORTS, Cluster, Passwords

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
    for name in ("cluster.py", "fixtures.py"):
        assert "DATABASE_URL" not in (sources / name).read_text()
