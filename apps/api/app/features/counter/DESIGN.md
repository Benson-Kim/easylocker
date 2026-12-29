# What a shop sees and says: design

The people behind a counter need to find a parcel while its buyer stands there, know what leaves with whom, and be believed when something is wrong. This feature shows them what is theirs and takes what they say to staff. It moves no parcel. Hand-offs come from the shop's phone, through custody.

## The list

`GET /locations/{id}/parcels?place=HERE|EXPECTED`, for whoever runs the place (`locations.operate`). Reading the directory of places is not enough, because the list has names. A place of somebody else is reported as missing.

| `place` | What is in it |
|---|---|
| `HERE` | What the place has by the record: to be collected, passing through, on its way back, or kept as evidence |
| `EXPECTED` | On its way to be collected here, or to be dropped off here by its seller. Not what is on its way back |

| Shown | Not shown |
|---|---|
| The buyer's first name | Family name, phone number, also not its end |
| `buyer_key`, the same for all parcels of one buyer on this list: the id of the first of them | Anything made from the number |
| The last day, null while its time stands still | Why it stands still |
| Whether money is still owed before the code, how much, and since when the buyer says it is paid | The declared value |
| Where it goes when that is not here, of a door only the area | The address |
| Who fetches it next, as planned: first name and carrier | |
| Whom the buyer lets collect, with the whole name to compare with an ID and since when. Only `HERE`, only when it is collected here, and not for our own staff | That somebody was named, to anybody else |

The contents are left out: a list of what is in a stock room is of use to a thief. The one exception is a parcel that this place has to look into before it is sealed, until it is taken in. That holds for goods the seller asked us not to name as well: whoever looks inside sees them.

## The shelf

The last word wins, from whichever phone. A shelf belongs to one stay: `stay_id` is the hand-off that brought the parcel in, so when it comes back later the old shelf is not shown. A shelf is refused while the hand-off that brings the parcel in is still on the shop's phone; the phone sends it again after it synced.

## What a shop says

`POST /locations/{id}/reports` answers with a number to quote. It opens a task among the custody exceptions, where staff look already, with a day by which somebody decides.

| `what` | When | Task |
|---|---|---|
| `NOT_FOUND` | The place has it by the record | `not_found_at_shop`, due after `grants.locked_answer_minutes`, because a buyer may be waiting |
| `NOT_ORDERED`, `EMPTY`, `DAMAGED` | The place has or had it, also after it was handed over | `shop_problem`, due after `custody.decide_within_hours` |

There is one open task of a kind for one parcel. What is said twice, or by a colleague, belongs to it and has the same number. Each report keeps its own words and who said it (`GET /counter-reports`, for staff, also by number). Words never reach the audit trail.

While a parcel is searched for it does not expire: the buyer cannot be late for what the shop cannot find. `POST .../found` ends the search and leaves the buyer at least `pickup.minimum_notice_hours`. Without it the search ends when the parcel moves (`custody.watch_parcels`) or when support resolves it.

A report freezes nothing and proves nothing. The buyer's own refusal, before the code, is the device event `RECIPIENT_REFUSED`. Goods that come back after the code are `PUT_BACK`.

## Who took it

When the staff were asked who collects, the hand-over says so in `taken_by`: `RECIPIENT`, `NAMED` with the moment since when, or `OTHER`. It never holds the name. `id_seen` says whether they saw an ID, and nothing else about it. Both are empty when nobody was asked: most parcels go to their buyer, and a question that is asked each time is answered without looking.

The shop is not asked for an ID because a parcel is worth much. That question alone would tell everybody at the counter which parcels to steal, and the list does not show a value for the same reason.

The right code is what opens the parcel in each case, and nobody is refused for a name: people have married names, short names and no ID with them. The buyer gets an SMS. It names the person only when the moment is that of the name in force, because a shop without network may have read an earlier one.

## Left for later

- When riders come: `leaves_with` has no time until there are trips.
- The seller is not told that a shop searches for a parcel. Support decides whether to call.
