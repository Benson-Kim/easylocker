from collections.abc import Callable, Iterator
from dataclasses import dataclass

from device_sim.encoding import JsonObject, canonical_json
from device_sim.stage import FORMAT_VERSION, Stage


@dataclass(frozen=True)
class ScenarioRun:
    header: JsonObject
    stage: Stage

    def json_lines(self) -> Iterator[bytes]:
        for line in (self.header, *self.stage.lines()):
            yield canonical_json(line) + b"\n"


@dataclass(frozen=True)
class Scenario:
    """`chaos_rows` and `example` name what this proves in the plan and the custody document."""

    name: str
    summary: str
    play: Callable[[Stage], None]
    chaos_rows: tuple[str, ...] = ()
    example: str | None = None

    def run(self, seed: str) -> ScenarioRun:
        stage = Stage(f"{self.name}/{seed}")
        self.play(stage)
        header = {
            "type": "scenario",
            "format_version": FORMAT_VERSION,
            "name": self.name,
            "seed": seed,
            "summary": self.summary,
            "chaos_rows": list(self.chaos_rows),
            "example": self.example,
        }
        return ScenarioRun(header, stage)
