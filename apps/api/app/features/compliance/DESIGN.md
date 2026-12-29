# Papers: design

A paper is a permit, a licence, an agreement or an insurance of one place, one organisation or one rider. Without some of them nothing new begins. What has already begun always comes to an end: a parcel on its way is never stranded by a paper.

## Which papers

| Subject | Paper | Without it |
|---|---|---|
| Location | `business_permit` | It takes no new parcels. Nobody can waive it |
| Location | `hosting_agreement` | It opens only as an interim opening, by two people |
| Organisation | `courier_licence` | None of its prices is offered, and none of its riders gets a parcel |
| Organisation | `carrier_agreement`, `liability_insurance`, `compliance_certificate` | Shown as missing. It stops nothing |
| Rider | `riding_licence` and `motor_insurance`, or `no_motor` for who walks or cycles | No parcel is given to this rider |

`domain/kinds.py` holds this table. A riding licence must have a class that the insured vehicle needs, by the settings `papers.motorcycle_classes`, `papers.three_wheeler_classes` and `papers.light_vehicle_classes`. An insurance that does not cover deliveries counts as none.

The platform's own organisation is a carrier like any other. Its riders carry under its own licence.

## The life of a paper

| From | Step | Refused when | To |
|---|---|---|---|
| — | `add` | The paper is about whoever adds it (`about_yourself`), belongs to another kind of subject, or is in another name (`other_name`) | `waiting` |
| `waiting` | `check` | By whoever added it (`second_person_needed`) or whom it is about; it is over (`paper_over`); the name no longer fits; the number is on a checked paper of somebody else (`number_used_elsewhere`); a courier licence was not looked up with its issuer (`ask_the_issuer`) | `checked` |
| `waiting` | `refuse` | — | `refused` |
| `checked` | `confirm` | As `ask_the_issuer` above | `checked`, looked up again |
| `checked` | `withdraw` | — | `withdrawn`, at once and by one person |

- Only `checked` papers count, from their first day to their last, by the date in Kenya. No job is needed for one to end.
- What is written on a paper never changes. A renewal is a new paper beside the old one. Two papers may cover a time together.
- Each paper has an owner, who sees to its renewal.
- `state=ending` lists what ends within `papers.tell_before_days` with nothing that follows. `state=unconfirmed` lists courier licences that nobody looked up for `papers.confirm_every_days`. An unconfirmed licence still counts.

Names are compared by their words, without regard to case, order, signs or the legal form of a business. Numbers are compared by letters and digits only. A check locks the number, so two checks at once cannot both find it free.

## Something new

A quote, a booking and a place need papers that count today and after `papers.must_last_days`. That keeps a parcel from being sold a trip that its papers do not cover. A rider needs them on the day the parcel is given.

A place whose permit ends keeps its status. It is not offered and reserves nothing, but it receives what is on its way, hands over and gives back. A booked parcel whose reservation ran out before it was collected gets its place again without a permit, because it was booked while there was one. It is offered again as soon as a new permit is checked.

The carrier's name and licence number are stored on each leg when it is planned, so that a parcel always shows under whose licence it went.

## What is kept from whom

- The number, the name on the paper and the registration of a vehicle are personal for a rider. Lists show the last three characters of a number. Reading one paper in full is written to the audit trail, which has neither numbers nor names.
- The number of a courier licence is public: customers see it with every price and parcel.
- `file_reference` says where the copy is kept. A link or an address is refused (`no_links`), because it would open for whoever has it. No copy is stored here.

## Permissions

`compliance.read` for reading, `compliance.manage` for the rest. Only operations manage papers.

## Left for later

- A copy of the paper itself. It needs private storage with its own access rules.
- Asking a licence register by itself. Until then a person looks it up and says how.
- Papers of devices.
