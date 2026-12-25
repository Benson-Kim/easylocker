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

## Adding a setting

Add a `SettingKey` to the registry. Leave `in_use` False until code reads it. Clients see the flag, so nobody turns a switch that does nothing. These are in use:

| Setting | Default | Scope |
|---|---|---|
| `capacity.reservation_hours` | 24 | organisation, location |
| `pickup.minimum_notice_hours` | 24 | organisation, location |
| `pricing.currency`, `pricing.quote_valid_minutes` | KES, 30 | platform |
| `locations.interim_activation` | on | platform |
| `approvals.valid_hours` | 72 | platform |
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

The others wait for the feature that enforces them. A change may carry a `reason`, and a change of a seller's limits always does.

## Limits on purpose

- Only staff whose permission reaches every organisation can read or change settings. Hosts have no screen for them.
- A scope is an organisation or a location. A country scope waits for the second country.
- A scope id is not checked against the location or organisation, so a mistyped id gives a value nobody reads.
