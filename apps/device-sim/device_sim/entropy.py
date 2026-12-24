import hashlib
import uuid


class SeededEntropy:
    """Repeatable random values. Never use it outside the simulator.

    A child stream depends only on the seed and its label, so adding a draw in one place
    does not change the values drawn in another.
    """

    def __init__(self, seed: str) -> None:
        self._seed = hashlib.sha256(f"easylocker/device-sim\n{seed}".encode()).digest()
        self._counter = 0

    def child(self, label: str) -> "SeededEntropy":
        return SeededEntropy(f"{self._seed.hex()}/{label}")

    def bytes(self, count: int) -> bytes:
        drawn = b""
        while len(drawn) < count:
            drawn += hashlib.sha256(self._seed + self._counter.to_bytes(8, "big")).digest()
            self._counter += 1
        return drawn[:count]

    def below(self, limit: int) -> int:
        return int.from_bytes(self.bytes(16), "big") % limit

    def uuid(self) -> str:
        return str(uuid.UUID(bytes=self.bytes(16), version=4))

    def digits(self, count: int) -> str:
        return "".join(str(self.below(10)) for _ in range(count))
