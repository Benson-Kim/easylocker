import json
from pathlib import Path

import pytest

from device_sim.__main__ import main
from device_sim.scenarios import SCENARIOS


def test_a_scenario_is_written_as_json_lines(tmp_path: Path) -> None:
    out = tmp_path / "run.jsonl"
    assert main(["run", "example-a-shop-offline", "--seed", "5", "--out", str(out)]) == 0
    lines = [json.loads(line) for line in out.read_text().splitlines()]
    assert lines[0]["type"] == "scenario"
    assert lines[0]["seed"] == "5"
    assert {"device", "parcel", "grant", "batch", "expected_event"} <= {
        line["type"] for line in lines
    }


def test_list_names_every_scenario(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["list"]) == 0
    assert [line.split()[0] for line in capsys.readouterr().out.splitlines()] == list(SCENARIOS)


def test_an_unknown_scenario_is_refused() -> None:
    with pytest.raises(SystemExit) as failure:
        main(["run", "nonsense"])
    assert failure.value.code == 2
