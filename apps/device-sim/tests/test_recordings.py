from pathlib import Path

import pytest

from device_sim.__main__ import main
from device_sim.recordings import field_app_files

FIXTURES = Path(__file__).parents[2] / "field" / "fixtures"


@pytest.mark.parametrize(
    ("name", "content"), [pytest.param(*made, id=made[0]) for made in field_app_files()]
)
def test_the_field_app_tests_with_todays_recordings(name: str, content: bytes) -> None:
    """Otherwise run: python -m device_sim record apps/field/fixtures"""
    assert (FIXTURES / name).read_bytes() == content


def test_no_recording_is_left_over(tmp_path: Path) -> None:
    assert main(["record", str(tmp_path)]) == 0
    kept = {path.name for path in FIXTURES.iterdir()} - {"README.md"}
    assert kept == {path.name for path in tmp_path.iterdir()}
