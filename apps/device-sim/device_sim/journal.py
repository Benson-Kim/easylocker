import json
import zlib
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from enum import Enum
from typing import Any

from device_sim.encoding import JsonObject, canonical_json
from device_sim.entropy import SeededEntropy
from device_sim.errors import PowerLostError


class PowerCut(Enum):
    BEFORE_WRITE = "before_write"
    MID_WRITE = "mid_write"
    AFTER_WRITE = "after_write"


@dataclass
class ArmedCut:
    point: PowerCut
    writes_before: int
    entropy: SeededEntropy
    fired: bool = False


class Flash:
    """Storage that keeps its bytes through a power cut, including half of an unfinished write."""

    def __init__(self, content: bytes = b"") -> None:
        self._content = bytearray(content)
        self._cut: ArmedCut | None = None
        self._powered = True

    @property
    def content(self) -> bytes:
        return bytes(self._content)

    @property
    def powered(self) -> bool:
        return self._powered

    def require_power(self) -> None:
        if not self._powered:
            raise PowerLostError("the device has no power")

    def arm_cut(self, point: PowerCut, entropy: SeededEntropy, writes_before: int = 0) -> ArmedCut:
        self._cut = ArmedCut(point, writes_before, entropy)
        return self._cut

    def cut_power(self) -> None:
        self._powered = False

    def restore_power(self) -> None:
        self._cut = None
        self._powered = True

    def append(self, data: bytes) -> None:
        """Return only once every byte is safe."""
        self.require_power()
        cut = self._cut
        if cut is None:
            self._content += data
            return
        if cut.writes_before > 0:
            cut.writes_before -= 1
            self._content += data
            return
        kept = {
            PowerCut.BEFORE_WRITE: 0,
            PowerCut.MID_WRITE: 1 + cut.entropy.below(len(data) - 1),
            PowerCut.AFTER_WRITE: len(data),
        }[cut.point]
        self._content += data[:kept]
        cut.fired = True
        self._cut = None
        self._powered = False
        raise PowerLostError("power was lost during a write")

    def replace_content(self, content: bytes) -> None:
        self._content = bytearray(content)


def _line(entries: Sequence[JsonObject]) -> bytes:
    text = canonical_json({"entries": entries})
    return b"%08x " % zlib.crc32(text) + text + b"\n"


def _intact(line: bytes) -> bool:
    checksum, _, text = line.partition(b" ")
    return checksum == b"%08x" % zlib.crc32(text)


class Journal:
    """Append-only records. A record counts only when its last byte was written.

    One record holds one or more entries, and a power cut keeps all of them or none.
    """

    def __init__(self, flash: Flash) -> None:
        self._flash = flash
        self._open_record: list[JsonObject] | None = None
        self.damaged = False
        self._inspect()

    def write(self, entry: JsonObject) -> None:
        self._flash.require_power()
        if self._open_record is None:
            self._flash.append(_line([entry]))
        else:
            self._open_record.append(entry)

    @contextmanager
    def one_record(self) -> Iterator[None]:
        """Everything written inside becomes one record. An inner use joins the outer one."""
        if self._open_record is not None:
            yield
            return
        self._open_record = []
        try:
            yield
        finally:
            entries, self._open_record = self._open_record, None
            if entries:
                self._flash.append(_line(entries))

    def entries(self) -> Iterator[dict[str, Any]]:
        for line in self._lines():
            if _intact(line):
                yield from json.loads(line.partition(b" ")[2])["entries"]

    def rewrite(self, change: Callable[[dict[str, Any]], JsonObject | None]) -> None:
        """Alter stored entries behind the device's back, as someone with the hardware could.

        None removes the entry.
        """
        changed = [entry for entry in map(change, self.entries()) if entry is not None]
        self._flash.replace_content(b"".join(_line([entry]) for entry in changed))

    def _lines(self) -> list[bytes]:
        return [line for line in self._flash.content.split(b"\n") if line]

    def _inspect(self) -> None:
        """Drop an unfinished last record. Anything else that does not check out is damage."""
        content = self._flash.content
        whole, newline, tail = content.rpartition(b"\n")
        lost_only_its_newline = bool(tail) and _intact(tail[:-1])
        self.damaged = lost_only_its_newline or not all(
            _intact(line) for line in whole.split(b"\n") if whole
        )
        if not self.damaged:
            self._flash.replace_content(whole + newline)


class DurableState:
    """Named values kept in the journal. The last one written wins."""

    def __init__(self, journal: Journal) -> None:
        self._journal = journal
        self._values: dict[str, Any] = {
            record["state"]: record["value"] for record in journal.entries() if "state" in record
        }

    def load(self, name: str) -> Any:
        return self._values.get(name)

    def save(self, name: str, value: JsonObject) -> None:
        self._journal.write({"state": name, "value": value})
        self._values[name] = json.loads(canonical_json(value))
