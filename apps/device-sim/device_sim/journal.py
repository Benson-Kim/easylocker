import json
import zlib
from collections.abc import Callable, Iterator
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
class _ArmedCut:
    point: PowerCut
    writes_before: int
    entropy: SeededEntropy


class Flash:
    """Storage that keeps its bytes through a power cut, including half of an unfinished write."""

    def __init__(self, content: bytes = b"") -> None:
        self._content = bytearray(content)
        self._cut: _ArmedCut | None = None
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

    def arm_cut(self, point: PowerCut, entropy: SeededEntropy, writes_before: int = 0) -> None:
        self._cut = _ArmedCut(point, writes_before, entropy)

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
        self._cut = None
        self._powered = False
        raise PowerLostError("power was lost during a write")

    def replace_content(self, content: bytes) -> None:
        self._content = bytearray(content)


def _line(record: JsonObject) -> bytes:
    text = canonical_json(record)
    return b"%08x " % zlib.crc32(text) + text + b"\n"


def _intact(line: bytes) -> bool:
    checksum, _, text = line.rstrip(b"\n").partition(b" ")
    return line.endswith(b"\n") and checksum == b"%08x" % zlib.crc32(text)


class Journal:
    """Append-only records. A record counts only when its last byte was written."""

    def __init__(self, flash: Flash) -> None:
        self._flash = flash
        self._drop_torn_tail()

    def write(self, record: JsonObject) -> None:
        self._flash.append(_line(record))

    def records(self) -> Iterator[dict[str, Any]]:
        for line in self._flash.content.splitlines(keepends=True):
            yield json.loads(line.partition(b" ")[2])

    def rewrite(self, change: Callable[[dict[str, Any]], JsonObject]) -> None:
        """Alter stored records behind the device's back, as someone with the hardware could."""
        self._flash.replace_content(b"".join(_line(change(record)) for record in self.records()))

    def _drop_torn_tail(self) -> None:
        kept = b""
        for line in self._flash.content.splitlines(keepends=True):
            if not _intact(line):
                break
            kept += line
        self._flash.replace_content(kept)


class DurableState:
    """Named values kept in the journal. The last one written wins."""

    def __init__(self, journal: Journal) -> None:
        self._journal = journal
        self._values: dict[str, Any] = {
            record["state"]: record["value"] for record in journal.records() if "state" in record
        }

    def load(self, name: str) -> Any:
        return self._values.get(name)

    def save(self, name: str, value: JsonObject) -> None:
        self._journal.write({"state": name, "value": value})
        self._values[name] = json.loads(canonical_json(value))
