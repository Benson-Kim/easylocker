import sys
from pathlib import Path

import pytest

TESTS = Path(__file__).resolve().parent
sys.path[:0] = [str(TESTS), str(TESTS.parent)]

from guard_support import SCRIPTS, TOOLS, run  # noqa: E402


@pytest.fixture(scope="session")
def gitleaks() -> Path:
    installed = run(SCRIPTS / "install-tool.sh", "gitleaks", TOOLS)
    assert installed.returncode == 0, installed.stderr
    return TOOLS / "gitleaks"
