"""Creates the operator's organisation and its first administrator, once.

Run it as: FIRST_ADMIN_PASSWORD=... python -m app.seed_admin EMAIL FULL_NAME PHONE
"""

import argparse
import sys
from collections.abc import Sequence
from uuid import uuid4

from pydantic import SecretStr

from app.consumers import CONSUMERS
from app.features.identity.commands.first_admin import CreateFirstAdmin
from app.features.identity.wiring import build_identity
from app.shared.clock import SystemClock
from app.shared.engine import build_engine, build_sessions
from app.shared.errors import AppError
from app.shared.rate_limits import build_rate_limiter
from app.shared.request_context import Actor, RequestContext
from app.shared.secret import Secret
from app.shared.settings import EnvironmentSettings, get_settings
from app.shared.uow import Transactions


class FirstAdminSettings(EnvironmentSettings):
    first_admin_password: SecretStr


def main(arguments: Sequence[str]) -> int:
    parser = argparse.ArgumentParser(prog="python -m app.seed_admin", description=__doc__)
    parser.add_argument("email")
    parser.add_argument("full_name")
    parser.add_argument("phone", help="also the operator's contact number")
    chosen = parser.parse_args(arguments)
    password = Secret(FirstAdminSettings().first_admin_password.get_secret_value())
    settings, clock = get_settings(), SystemClock()
    engine = build_engine(str(settings.database_url), pool_size=1, max_overflow=0)
    context = RequestContext(Actor.system(), uuid4().hex, clock)
    try:
        with Transactions(build_sessions(engine), CONSUMERS).begin(context) as uow:
            command = CreateFirstAdmin(chosen.email, chosen.full_name, chosen.phone, password)
            identity = build_identity(settings, build_rate_limiter(settings, clock))
            identity.first_admin(uow).create(command)
    except AppError as error:
        print(f"nothing changed: {error.message}", file=sys.stderr)
        return 1
    finally:
        engine.dispose()
    print("the first administrator can sign in")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
