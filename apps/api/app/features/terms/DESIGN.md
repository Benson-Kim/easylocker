# Terms: design

What sellers agree to before they book. The texts are not in the code: people write them, other people publish them, and no release is needed for a new one.

## A text

| From | Step | Who | To |
|---|---|---|---|
| — | `POST /terms` | Operations | `draft`, one at a time |
| `draft` | `publish` | Somebody else of operations, signed in just now | `published`, with the next number |
| `draft`, or `published` before its start | `withdraw` | Operations | `withdrawn` |

A text is never edited. Whoever finds a mistake withdraws it and writes another. Each has an English and a Swahili version, a few words on what changed, and where its approval is kept.

It starts `terms.notice_days` (30) after it was published, or later when the writer wished so. An earlier start is refused (`notice_too_short`). The first text starts at once, since nobody agreed to another. Only one can wait for its start (`terms_coming`). It stays in force until another starts.

When it is published every administrator of an active seller gets a message.

## Agreeing

Anybody can read the text in force, and the one that comes next, also before they register. An administrator of a seller agrees, never its other people and never our staff. They send the digest of the text on their screen back, so nobody agrees to words they did not see (`other_text`). They can agree to the next text before it starts.

`terms_acceptance` is append-only: which seller, which text, by whom, when, in which language, and the digest. A seller reads its own, and old texts stay readable at `/terms/published/{id}`.

## What depends on it

A booking, and nothing else. Without a text in force nobody books (`terms_missing`). A seller who did not agree to the one in force hears `terms_not_agreed`. Quotes, cancelling, returns and parcels on their way go on.

`terms_at(session, moment)` says which text applies to a parcel, from the time of its booking. A later one changes nothing about it.

## Before the first booking

Publish a text. Until then the server takes no booking. The tests have one of their own (`devdb/papers.py`).

## Left for later

- A second message shortly before new terms start, to those who did not agree yet.
- Terms for shops, riders and carriers. Those are agreements that both sides sign.
