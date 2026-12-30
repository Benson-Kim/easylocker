import argparse
import json
import sys
from collections.abc import Sequence
from uuid import UUID, uuid4

from app.consumers import CONSUMERS
from app.shared.clock import SystemClock
from app.shared.consumers import Consumers
from app.shared.dead_letters import MAX_LISTED, DeadLetter, DeadLetters
from app.shared.engine import build_engine, build_sessions
from app.shared.errors import AppError
from app.shared.request_context import Actor, RequestContext
from app.shared.settings import DatabaseSettings
from app.shared.uow import Transactions


def parse(arguments: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="python -m worker.dead_letters")
    actions = parser.add_subparsers(dest="action", required=True)
    listing = actions.add_parser("list", help="show dead letters, oldest first")
    listing.add_argument("--consumer")
    listing.add_argument("--limit", type=int, default=50, help=f"at most {MAX_LISTED}")
    for name, purpose in (
        ("requeue", "deliver again, with a fresh retry window"),
        ("skip", "give up for good and let later messages for the subject through"),
    ):
        action = actions.add_parser(name, help=purpose)
        action.add_argument("ids", nargs="+", type=UUID)
        action.add_argument("--operator", required=True, help="who is doing this")
        action.add_argument("--reason", required=True)
    return parser.parse_args(arguments)


def describe(letter: DeadLetter) -> str:
    subject = letter.subject
    return json.dumps(
        {
            "id": str(letter.id),
            "consumer": letter.consumer,
            "topic": letter.topic,
            "subject": f"{subject.kind}:{subject.id}" if subject else None,
            "request_id": letter.request_id,
            "attempts": letter.attempts,
            "last_error": letter.last_error,
            "created_at": letter.created_at.isoformat(),
        }
    )


def act(chosen: argparse.Namespace, transactions: Transactions) -> None:
    """All the given ids are changed together, or none is."""
    context = RequestContext(Actor.system(), uuid4().hex, SystemClock())
    with transactions.begin(context) as uow:
        letters = DeadLetters(uow)
        if chosen.action == "list":
            for letter in letters.listing(consumer=chosen.consumer, limit=chosen.limit):
                print(describe(letter))
            return
        change = letters.requeue if chosen.action == "requeue" else letters.skip
        for message_id in chosen.ids:
            change(message_id, operator=chosen.operator, reason=chosen.reason)
    print(f"{chosen.action}: {len(chosen.ids)} done")


def main(arguments: Sequence[str], consumers: Consumers = CONSUMERS) -> int:
    chosen = parse(arguments)
    engine = build_engine(str(DatabaseSettings().database_url), pool_size=1, max_overflow=0)
    try:
        act(chosen, Transactions(build_sessions(engine), consumers))
    except AppError as error:
        print(f"nothing changed: {error.message}", file=sys.stderr)
        return 1
    finally:
        engine.dispose()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
