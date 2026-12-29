"""Makes a system administrator when nobody is left who can ask for one or agree.

Run it as: EMERGENCY_ADMIN_PASSWORD=... python -m app.emergency_admin EMAIL FULL_NAME PHONE REASON
"""

import argparse
import sys
from collections.abc import Sequence
from uuid import uuid4

from pydantic import SecretStr

from app.consumers import CONSUMERS
from app.features.identity.commands.emergency_admin import MakeEmergencyAdmin
from app.features.identity.wiring import build_identity
from app.shared.clock import SystemClock
from app.shared.engine import build_engine, build_sessions
from app.shared.errors import AppError
from app.shared.rate_limits import build_rate_limiter
from app.shared.request_context import Actor, RequestContext
from app.shared.secret import Secret
from app.shared.settings import EnvironmentSettings, get_settings
from app.shared.uow import Transactions


class EmergencyAdminSettings(EnvironmentSettings):
    emergency_admin_password: SecretStr


def main(arguments: Sequence[str]) -> int:
    parser = argparse.ArgumentParser(prog="python -m app.emergency_admin", description=__doc__)
    parser.add_argument("email")
    parser.add_argument("full_name")
    parser.add_argument("phone")
    parser.add_argument("reason", help="kept for good; who decided this, and why")
    chosen = parser.parse_args(arguments)
    password = Secret(EmergencyAdminSettings().emergency_admin_password.get_secret_value())
    settings, clock = get_settings(), SystemClock()
    engine = build_engine(str(settings.database_url), pool_size=1, max_overflow=0)
    context = RequestContext(Actor.system(), uuid4().hex, clock)
    command = MakeEmergencyAdmin(
        chosen.email, chosen.full_name, chosen.phone, password, chosen.reason
    )
    try:
        with Transactions(build_sessions(engine), CONSUMERS).begin(context) as uow:
            identity = build_identity(settings, build_rate_limiter(settings, clock))
            identity.emergency_admin(uow).make(command)
    except AppError as error:
        print(f"nothing changed: {error.message}", file=sys.stderr)
        return 1
    finally:
        engine.dispose()
    print("the administrator can sign in, and this is on record as an emergency")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
