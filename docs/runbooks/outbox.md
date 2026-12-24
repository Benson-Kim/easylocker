# Outbox and worker

Notifications, provider calls and unlock commands leave through the `outbox` table. A command writes an event in its own transaction, and that creates one row for each consumer of the event. The worker (`python -m worker`) delivers the rows after the commit.

## What a consumer can rely on

- **At least once.** A message can arrive again after a crash or a lost lease. `Message.id` is the same every time. Give it to the provider as the deduplication key, and make the handler's own rows unique on it.
- **Recording can fail after sending.** If the provider accepted the message but the worker could not record it, the message is sent again after the 60 second lease.
- **Order only when asked for.** A consumer marked `ordered` gets one subject's events, across all of its topics, one at a time in the order they were written. This holds only if the command that writes the event holds the lock on that subject's row (`SELECT ... FOR UPDATE`). A new subject needs no lock.
- **Its own retries.** Two consumers of one event do not affect each other.
- **A deadline.** `Work.time_left()` says how long the handler has. Use it as the provider timeout. Never keep a transaction open during a provider call. A handler that ignores its deadline is not interrupted: it is reported, and after 50 seconds the whole process exits.
- **A sign that it was tried before.** `Message.redelivered` is true from the second attempt on, also after an operator requeues the message. Ask the provider what it knows before sending again.
- **A way to wait.** When the answer is not there yet, return `RetryLater(after)`. That is not a failure: it logs one `outbox.postponed` line. The retry window still ends it, with the reason `StillPending`.
- **Who caused it.** `Message.actor` is the original actor, with the provider's name or the person they acted for. What the handler writes is recorded as the system, with the same request id.

An event with no consumer is refused when it is written. Deploy a consumer together with its first event. A worker claims only the consumer and topic pairs it has, so rows for a new consumer, or a new topic on an existing one, wait untouched for a worker that knows them. The API and the worker may therefore be released in either order, as long as every running worker is this version or later: workers built before the pair check take any topic of a consumer they know. A consumer that was renamed or removed leaves its rows waiting. Each worker logs `outbox.unknown_waiting` with a count every minute.

A delayed event (`available_at`) is refused for an ordered consumer, because it would hold back the subject's later events. Give it a topic of its own with an unordered consumer.

## Lanes

| Lane | Threads per process | For |
|---|---|---|
| `unlock` | 2 | Locker commands |
| `code` | 2 | One-time codes and nothing else |
| `payment` | 2 | Payment providers |
| `message` | 4 | SMS, WhatsApp, email |
| `bulk` | 1 | Reports, feeds and other work that can wait |
| `default` | 2 | Everything else |

Lanes share nothing but the database. Each has its own threads and its own budget of 60 retries a minute per process. When the budget is spent, first attempts continue and retries wait.

Within a lane, first attempts go before retries, however long the retries have been due. A consumer that shares its lane leaves one thread free for the others, or holds at most `max_threads`.

One process runs every lane, which is meant for development. **In production run `unlock` and `payment` apart from the rest**, because a handler that hangs ends its whole process:

```bash
python -m worker --lanes unlock payment
```

```bash
python -m worker --lanes code message bulk default
```

Make sure that every lane is covered by some process. Messages in a lane that nobody runs wait without any error. A process uses one database connection per thread, plus one.

## Retry window

A failed message is tried again after about 2 seconds, then 4, 8 and so on up to 5 minutes, with jitter. By default it is given up 24 hours after it was due, and never before its fifth attempt. That window covers a provider outage of hours. A consumer sets its own with `RetryPolicy`:

| Example | Setting |
|---|---|
| A sign-in code, useless after 10 minutes | `give_up_after=timedelta(minutes=10)` |
| Something that must never be dropped | `give_up_after=None` |

These are not retried: `PermanentFailure`, and refusals such as `NotFound` or `Forbidden`. `Conflict` and `Unavailable` are.

A message whose worker disappears five times in a row is given up with the reason `LeaseExpired`, because it is probably what kills the worker.

## Dead letters

A message that is given up is dead. The worker logs `outbox.dead_lettered` as an error, and the consumer's `on_dead` runs in the same transaction, for example to mark a payment as unknown. For an ordered consumer, a dead message **holds back every later message for its subject** until someone acts.

Run these from `apps/worker` with the worker's own environment:

```bash
python -m worker.dead_letters list --consumer note.feed
```

```bash
python -m worker.dead_letters requeue <id> --operator <name> --reason "provider is back"
```

```bash
python -m worker.dead_letters skip <id> --operator <name> --reason "sent by hand"
```

- **Requeue** once the cause is fixed. The message starts a new retry window, and its attempts keep counting, so the handler sees `redelivered`. It may already have reached the provider, so check first if the provider does not deduplicate.
- **Skip** when it must not be sent. It is never delivered, and later messages for the subject continue.
- Several ids can be given at once. They all change, or none does.
- Both are recorded in `audit_entry` with the operator and the reason. Do not put phone numbers or codes in the reason.

`last_error` holds only the kind of error. Search the logs for the `request_id` to see the rest.

## Alerts

| Log event | Meaning | Do |
|---|---|---|
| `outbox.dead_lettered` | A message was given up | See above |
| `worker.handler_overran` | A handler ignored its timeout | Fix the handler: it must pass its time left to the provider call |
| `worker.handler_stuck` | A handler was still running 50 seconds into its 60 second lease. The worker claims nothing more, gives other deliveries up to 8 seconds to finish, and exits with code 70 | Let the supervisor restart it. The message is delivered again |
| `worker.thread_died` | A lane lost a thread. The process exits with code 70 | Let the supervisor restart it |
| `outbox.unknown_waiting` | Rows wait for a consumer or topic this worker lacks | Normal during a rollout. Afterwards, deploy a worker that still has the consumer, and let it empty |
| `worker.loop_failed` | A claim or a settlement failed, usually because of the database | It keeps trying, waiting up to 10 seconds between tries. Check the database |
| `outbox.on_dead_failed` | The consumer's `on_dead` failed. The message is dead, but nobody was told | Correct the affected record by hand |

Run the worker under a supervisor that restarts it. On `SIGTERM` it finishes what it is delivering, for up to 35 seconds, so allow it 40.

## Not built yet

Queue depth, oldest age and a worker heartbeat are not published, and delivered rows are not deleted. Both are needed before the first deployment.
