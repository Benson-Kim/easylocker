# Settings: design

Values operations may change without a release. The known names are a typed registry in `domain/registry.py`. A name that is not there is refused.

## How a value is found

`SettingValues.value(key, at, placement)` returns the newest row at or before `at`, for the narrowest scope that has one: location, then organisation, then platform, then the default in the registry. A key says which scopes it allows.

Rows are only ever added. `revision` counts the changes of one name in one scope. A client sends the revision it saw as `version`. A unique constraint on name, scope and revision makes two changes at the same time end as one success and one 409.

## Invariants

| Rule | Held by |
|---|---|
| Unknown names and values outside the rule are refused | `known`, `SettingKey.parse` |
| A setting never changes in the past | `SettingChange.after` |
| A stale change is refused (I43) | `SettingChange.after`, unique revision |
| History is kept | Append-only table |

## Settings that take two people

Two people change what decides when a second person is needed, how hard a code is to guess, who comes in and how much they see (`approvals.*`, `grants.*`, `invitations.*`, `staff.*`, `locations.interim_activation`), how long a parcel may stay on a shelf beyond its last day (`pickup.more_time*`), what the menu for basic phones may do that cannot be undone (`phone_menu.*`), what is paid and to whom (`liability.*`, `pay_on_delivery.*`, `payment.*`, `points.*`, `pricing.currency`, `sellers.max_declared_value`), and when somebody looks for a parcel, a rider or a missing record (`custody.*`, `riders.*`, `watch.*`, `sellers.staffed_first_parcels`). For messages that is the number people call, because whoever changes it alone sends every worried buyer to a phone of their own (`messages.support_phone`); what tells us that nothing gets out or that nobody was reached (`messages.alarm_after_minutes`, `messages.take_over_minutes`); and what decides whether a parcel counts as late at all, which could keep buyers and sellers from ever hearing of it (`messages.expected_after_days`, `messages.closed_days`). The names our messages come from are not settings: they are in the environment of the servers. One person changes the other settings of messages: the language and the hours of support, which anybody sees at once; quiet hours and the hour of a late notice, which move a message by hours and never stop it; how often a late notice is repeated, which is at least once; and retries and time limits, where a wrong value costs money or seconds and what fails still becomes a task. One person also changes how much fits, how fast people may book, how often a door is visited and how long a quote or a place is kept: a wrong value there is seen the same day and costs little. `PUT /settings/{name}` refuses the first kind with `second_person_needed`, whichever way the value moves and also for a later day. One person asks at `/setting-requests`, with a reason, and the value is set or planned the moment a colleague approves. The list of settings shows `needs_two_people`. A key can name one safe value (`one_may_choose`) that one person may set alone: `phone_menu.*` is switched off by whoever first sees that something is wrong.

| Rule | Held by |
|---|---|
| Two different people, and the first still works here | `SettingRequest.approve`, CHECK `two_people`, `Standing` (`asker_left`) |
| What was asked is what is set | The request keeps the value, the scope, the day and the revision it saw. After another change it is stale |
| One open request for a setting in a scope | Partial unique index `uq_setting_request_open` |
| A stolen sign-in is not enough | Both need a sign-in of the last `staff.fresh_minutes` (`proof_needed`) |
| A request ends | After `approvals.valid_hours` |

A plan stays when one of the two leaves after both agreed. To take it back, ask for another value.

## Adding a setting

Add a `SettingKey` to the registry. Leave `in_use` False until code reads it. Clients see the flag, so nobody turns a switch that does nothing. These are in use:

| Setting | Default | Scope |
|---|---|---|
| `capacity.reservation_hours` | 24 | organisation, location |
| `pickup.minimum_notice_hours` | 24 | organisation, location |
| `pricing.currency`, `pricing.quote_valid_minutes` | KES, 30 | platform |
| `locations.interim_activation` | on | platform |
| `approvals.valid_hours` | 72 | platform |
| `staff.fresh_minutes`, `staff.idle_minutes` | 15, 60 | platform |
| `staff.looks_told_after`, `staff.looks_at_most` | 200, 400 in an hour | platform |
| `staff.day_looks_told_after`, `staff.day_looks_at_most` | 600, 1200 in 24 hours | platform |
| `invitations.valid_days` | 7 | platform |
| `pay_on_delivery.remind_seller_minutes` | 5 | platform |
| `pay_on_delivery.wait_or_leave_minutes` | 15 | platform |
| `pay_on_delivery.support_after_hours` | 24 | platform |
| `grants.second_person_above_value` | 5000.00 | platform |
| `bookings.per_person_per_minute` | 30 | organisation |
| `bookings.per_seller_per_minute` | 120 | organisation |
| `bookings.prepay_refusals_per_day` | 5 | organisation |
| `sellers.parcels_per_day` | 10 | organisation |
| `sellers.max_declared_value` | 10000.00 | organisation |
| `sellers.staffed_first_parcels` | 3, and 0 turns the rule off | organisation |

The others wait for the feature that enforces them. A change may carry a `reason`. A change of a seller's limits and one that takes two people always do.

## Limits on purpose

- Only staff whose permission reaches every organisation can read or change settings. Hosts have no screen for them.
- A scope is an organisation or a location. A country scope waits for the second country.
- A scope id is not checked against the location or organisation, so a mistyped id gives a value nobody reads.
