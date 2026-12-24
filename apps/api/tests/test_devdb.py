from pathlib import Path

import pytest
from devdb.cluster import SYSTEM_CLUSTER_PORTS, Cluster, Passwords


@pytest.mark.parametrize("port", sorted(SYSTEM_CLUSTER_PORTS))
def test_system_cluster_ports_are_refused(tmp_path: Path, port: int) -> None:
    with pytest.raises(ValueError, match="system cluster"):
        Cluster(data_dir=tmp_path, port=port, passwords=Passwords("a", "o", "p"))
