import socket
import sys
from urllib.parse import urlsplit

from app.shared.settings import get_settings


def reachable(url: str, default_port: int) -> bool:
    parts = urlsplit(url)
    try:
        with socket.create_connection(
            (parts.hostname or "localhost", parts.port or default_port), 3
        ):
            return True
    except OSError:
        return False


def main() -> int:
    settings = get_settings()
    targets = {
        "postgres": (str(settings.database_url), 5432),
        "redis": (str(settings.redis_url), 6379),
    }
    failed = [name for name, (url, port) in targets.items() if not reachable(url, port)]
    for name in targets:
        print(f"{name}: {'unreachable' if name in failed else 'ok'}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
