from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from typing import Any


def at_once(*steps: Callable[[], Any]) -> list[Any]:
    """Each in a thread of its own, let go in the same moment. Their answers in the same order."""
    together = Barrier(len(steps))

    def one(step: Callable[[], Any]) -> Any:
        together.wait()
        return step()

    with ThreadPoolExecutor(len(steps)) as pool:
        return list(pool.map(one, steps))
