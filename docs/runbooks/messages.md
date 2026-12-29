# Runbook: messages

Design: ADR 0020. States: `docs/domain/state-machines.md`, section 17. What happens when a provider is lost: `docs/domain/degraded-modes.md`, section 5.

## Setting it up

1. Register one sender name with each provider, 3 to 11 letters, digits, `-` or `_`, no space. Safaricom refuses names that say nothing, such as INFO.
2. Set `SMS_PROVIDERS`, `SMS_REPORT_SECRET`, `PUBLIC_API_URL` and the values of each provider in the environment of the API and the worker (`.env.example`). The worker names what is missing and does not start. The API starts without them and logs `messages.nothing_can_be_sent`. Give both the same values: an API that does not know a provider refuses its reports, and then every message is sent twice.
3. In the account of Africa's Talking, set the address for delivery reports to `https://<api>/message-reports/africastalking/<SMS_REPORT_SECRET>`. Infobip is told its address with each message.
4. The secret is in the address, so the proxy in front of the API must not write the path of `/message-reports/` to its log. The API itself does not.
5. Set `messages.support_phone`, `messages.support_opens_hour` and `messages.support_closes_hour`. Until there is a number, no message names one. The number takes two people, at `/setting-requests`: whoever changes it alone would answer every worried buyer.
6. Send a message to a phone of your own on Safaricom, Airtel and Telkom, and look at `/messages/summary`.

To change the secret: set the new one, restart, change the address at Africa's Talking. Reports that come to the old address in between are refused, and those messages are sent once more by the other provider.

## What is sent, and when

| Kind | To | When |
|---|---|---|
| `coming` | Recipient | The parcel has left the seller. Not at booking: a seller could otherwise write to strangers through us |
| `code_at_shop` | Recipient | It is reported at the shop. Place, landmark, hours, last day, code |
| `code_for_door` | Recipient | The last leg to a door is the next one |
| `code_replaced` | Recipient, seller | A new code after an earlier one was sent |
| `pay_seller` | Recipient | With the arrival, when money is due. Never in the message with the code |
| `more_time` | Recipient | They asked for more time and got it. The new last day, to show to a shop that still sees the old one |
| `last_day` | Recipient | 24 hours before the time to collect ends. Again when that moves |
| `late`, `late_to_buyers` | Recipient, seller | From `messages.late_from_hour` on the expected day, or `messages.last_hour` when a rider is out with it. One for all parcels of a seller to one person. Again only when the new day is over, and at most `messages.most_late_notices` times |
| `going_back`, `refused`, `refused_by_buyer`, `put_back`, `sealed`, `place_out`, `place_back` | Recipient or seller | As it happens |
| `code_locked` | Recipient | Wrong codes locked it |
| `phone_check` | Recipient | Somebody asked on the page to let another person collect, to change the place or to refuse. The code proves that they hold the phone. It names what it does, collects nothing, and is no task for support when it fails, because whoever asked is still at the page |
| `payment_…`, `money_…` | Both | Pay on delivery, `docs/domain/state-machines.md` section 9 |
| `code_for_pick_up`, `code_for_return`, `place_lost` | Everybody who runs the seller's account | As it happens |
| `code_for_hand_on` | The colleague who takes parcels over | When they are asked. One code for all of them |
| `phone_on_hold`, `terms_will_change` | The person who works with the phone; whoever runs the shop | As it happens |
| `emergency_admin`, `many_parcels`, `new_approver` | Everyone who can approve a colleague, not the person it is about. All are in `GET /staff-notices` too | At once, also at night |
| `way_in_searched`, `many_phone_checks` | Everyone in operations and the administrators | At once, also at night, at most once an hour. After the second no more of these codes leave until the hour is over |
| `not_sent`, `do_not_send` | The recipient; everybody who runs the seller's account | When the recipient refuses a parcel before it was sent |
| `other_collector` | Recipient | Each time they let somebody else collect |
| `number_will_change` | The number the parcel has until now | At once, also at night, when two people agreed to another one. Not a task when it reaches nobody |
| `we_wrote_you_have_it` | Recipient, and the number the parcel had before a change | At once when our staff write that they have the parcel and no device recorded it. It has to arrive: also without a report it becomes a task, and somebody calls |
| `what_we_found`, `what_we_found_for_you` | The recipient; whoever else said that we wrote something wrong | When somebody has looked. One of a few sentences in `app/partners/messages.py`, never typed |
| `made_answerable` | The rider, everybody who works at the shop or books for the seller | When a parcel is put down to them. It names no parcel |
| `ask_about_number` | Everybody who books for the seller | Our staff wrote down another number, and the seller has to say yes in EasyLocker |
| `buyers_number_changes` | The same people | With `number_will_change` |
| `sign_in_code`, `password_changed`, `email_not_accepted`, `till_changed` | The person | As it happens |
| `fee_returned` | | Has a text and no cause yet: refunds are not built |

The expected day is `messages.expected_after_days` working days after the parcel left its seller, without Sundays and `messages.closed_days`. Easter and the days that follow the moon are not in the default: add them each year.

The page for buyers asks for all 13 digits, so the first text that a buyer gets about a parcel holds them, in groups of 4, 4 and 5 as on the label, and says that we never send payment links. "First" means that no earlier text with the whole number was taken by a network for this phone: one that failed, was muted, went to another number or was never confirmed does not count. A text with the buyer's code holds the whole number as well. Every other text has the last five digits.

When a text gets too long, these go first: the help line, "give it only at the counter", the landmark, the opening hours. The code, the shop, the last day and the whole number stay. In a first text the sentence about payment links stays as well; with the longest names there is no room for it when the first text is a replaced code, a payment that waits, money to come back or a place that is out. The next text about the same parcel then says it.

No text says where to type the number, because phones make a link of an address. The label and the poster in the shop say it, and support says it on the phone.

## "I got no message"

Open the parcel's messages. Each try shows the provider, whose number it went to (the buyer's, the one before it was corrected, the seller's), and why it failed. It never shows digits of the number: beside a parcel number they are half of the way into the buyer's page. Never read a code to anybody. Send it again from the parcel's codes, or let two people release the parcel.

| Because | What it means | Do |
|---|---|---|
| `phone_off` | Off or without network. Sent again after 30 minutes | Wait, or call another number the seller has |
| `wrong_number` | The network does not know it | Ask the seller for the right one, or let them ask in EasyLocker. Write it down at `/parcels/{id}/recipient-phone-changes`. A new code follows after the wait |
| `blocked` | The person, or a register, blocks the sender | Ask them to unblock it at their network |
| `no_route` | No provider reaches this network or country | Call them |
| `no_report` | Nobody said what became of it | Ask whether it came |
| `no_credit`, `not_allowed` | Our account: empty, wrong key, or the sender name is not registered | Fix it now. The other provider carries everything meanwhile |

## The alarm `messages.nothing_gets_out`

No provider takes anything. Look at the balance and the status page of both, then at the network of the server. Messages wait and leave by themselves, codes first. Tell sellers in your own words if it lasts longer than an hour: their buyers wait for codes.

To take a provider out, remove it from `SMS_PROVIDERS` and restart the worker.

## A message in our name that is not ours

Ask for the last five digits of the parcel. The buyer's own page answers the same question once they are let in: when we wrote to the number the parcel has now, and what kind of message it was. This feature has no way in of its own. The page calls `show_sent_to_recipient` and `choose_for_recipient` in `messages/wiring.py` with the id of the parcel.

## Many at once

Codes have a lane of their own with 4 threads. Each message takes one call to a provider, so a worker sends about 4 codes for each call time: with half a second for a call, 1,000 codes in about two minutes. Start a second worker with `--lanes code` for more. On a test machine with 2 busy cores and a provider that answers in 20 ms, 5,000 messages at once were all sent once, in 3 minutes and 16 seconds. The 1,000 codes among them were done after 73 seconds. A real provider is slower.

## A code that proves a phone

`tell_phone_check(uow, parcel_id, check_id, wish)` in `messages/wiring.py` sends it, once for each check, in the lane for codes. The feature that asks gives `message_partners` its `PhoneChecks`: `live(check_id)` returns the code and until when it works, the same code each time, and nothing once it was used, replaced, is over, or the phone was corrected. The code is read when the message leaves and is not stored here. The feature that asks also limits how often. Code that means the code to collect uses `COLLECTION_CODES`, never `CODES`.

## Not built: replies and missed calls

People cannot answer a sender name. Replies need a short code or a number of our own, and missed calls need a number at a voice provider. Both then end in a request to call back, which needs the support cases. What this feature will call:

```python
class CallBackRequests(Protocol):
    def ask(self, wish: CallBackWish) -> UUID:
        """Joins the caller's transaction. One open request for a number: another cause is added
        to it, and its deadline never moves later. Returns the request."""

@dataclass(frozen=True)
class CallBackWish:
    key: str                  # provider + its id of the call or the message; a repeat changes nothing
    phone: Secret             # as the network gave it, E.164; it proves nothing about the caller
    cause: Literal["missed_call", "reply"]
    parcel_ids: Sequence[UUID]  # going-on parcels of this number, newest first, at most 20
    text: str | None          # what they wrote, at most 480 letters, cleaned; None for a call
    happened_at: datetime
    due_at: datetime          # one opening hour of support later, never in closed hours
```

It has to give each request an owner (the support person on duty), a deadline, a list ordered by it, an alarm before it passes, and an end with a note. This feature will then add the routes for the two callbacks, STOP, LUGHA (language) and STATUS as answers without a person, and a limit for each number.
