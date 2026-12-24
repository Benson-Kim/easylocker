from dataclasses import dataclass

from fastapi import Request
from sqlalchemy import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.shared.clock import Clock
from app.shared.settings import Settings


@dataclass(frozen=True)
class Kernel:
    """What the running application shares between requests. Built once, at startup."""

    settings: Settings
    engine: Engine
    sessions: sessionmaker[Session]
    clock: Clock


def get_kernel(request: Request) -> Kernel:
    kernel: Kernel = request.app.state.kernel
    return kernel
