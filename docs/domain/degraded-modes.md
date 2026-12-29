# Degraded modes

What each function does when a dependency is lost. Objectives are proposals (research 07, section 6) to be replaced by pilot measurements. "Budget" is how the function is judged: the listed outcomes count as failures.

Dependencies: **N** mobile network at the device, **C** our cloud, **P** mains power at the site, **M** the payment provider, **S** an SMS provider, **D** the device itself.

## 1. Accept a parcel (booking, collection, receipt at a point, deposit in a locker)

Objective: 99.9% of physical acceptances recorded durably on a device before the sender leaves; 99% on the server within 15 minutes of reconnecting.

| Lost | What still works | What stops | How it recovers |
|---|---|---|---|
| N or C | Scan-in, collect and deposit against the manifest already on the device; receipt code shown on screen | New bookings from that device; live capacity checks (the device uses its last known limit) | Events sync in order; over-limit receipts raise a capacity alert, not a refusal after the fact |
| P | Phones on battery; lockers on battery for the rated hours | Locker deposit once the battery is flat (doors stay locked) | Boot polls every door, resumes |
| S | Everything; the sender sees the receipt on the device | SMS receipt | Second provider; receipt available by USSD |
| D | A second device at the location; the printed manifest with per-parcel codes | Nothing, if paper is used | Paper keyed in as `MANUAL` events |

Budget: an acceptance with no durable record; a record that never reaches the server.

## 2. Hand over (to a recipient, at a door, a point or a locker)

Objective: 99% of valid codes release on the first attempt, with or without network; 100% of releases leave an event.

| Lost | What still works | What stops | How it recovers |
|---|---|---|---|
| N or C | Code verified on the device from armed grants; event stored | Handover of parcels whose grants were never armed on that device; pay-at-handover | Sync; grants for expected parcels are pushed ahead of arrival to avoid this |
| P | As above on battery | Locker pickup after the battery is flat | Staff release under dual control with identity check, logged (I26) |
| M | All prepaid handovers | Parcels with a fee or pay-on-delivery due: "payment pending", deadline paused | Status query; second payment path. For pay-on-delivery the seller confirms what they see in their till, or waives; the pause begins 15 minutes after the recipient says they paid. The device is sent the recipient's code once the seller has answered, so a device that is offline by then cannot hand over |
| S | Two people of support release the parcel after identity questions (USSD is not built) | Pickup without a code | Second provider |
| D (recipient has no phone to hand) | Code written down; named proxy with ID at a staffed point | Unattended pickup without the code | Support-assisted path |
| D (releasing device dead) | Another paired device; paper manifest at a staffed point | Locker with a dead controller | Maintenance ticket; service access |

Accepted risk: a code revoked on the server still works at an offline device until its cap expires (H46). The cap is a setting; the event is logged as known-risk.

Budget: a valid code refused; a release with no event; a release on an unconfirmed payment.

## 3. Prove handover

Objective: every handover bound to a recipient-held code, a place and a time.

| Lost | Behaviour |
|---|---|
| N or C | Proof stored in the device log and synced |
| GPS | Code alone is sufficient; missing position recorded as such; never blocks |
| Camera or object store | Photo queued on the device; handover proceeds |

Budget: a `DELIVERED` parcel whose handover event has no consumed grant.

## 4. Collect the platform fee

Objective: every prompt settled (paid, failed, cancelled, expired) within 5 minutes; every `UNKNOWN` settled within 24 hours; zero releases unconfirmed.

| Lost | Behaviour |
|---|---|
| Callback lost | `UNKNOWN` after the wait; status query settles it |
| M down | "Payment pending"; PayBill reference offered; no new prompt while one is open; deadlines paused; prepaid work unaffected |
| N at the device | No payment can start there; a payment already confirmed and pushed to the device still releases |
| C | No payments; prepaid handovers continue |

Offline acceptance of payment is not offered. Budget: an `UNKNOWN` past its deadline; a double charge; a release without confirmation.

## 5. Notify

Objective: 95% of codes reach the recipient within 2 minutes.

| Lost | Behaviour |
|---|---|
| One SMS provider, or silent drops | The second provider sends the same code when the first refuses, does not answer, or has sent no report after `messages.code_report_seconds` (90). A provider rests a minute after three faults of its own in a row. When fewer than half of its last messages arrived it goes last for 15 minutes |
| Both providers | The message waits and is tried again at least every few minutes, for as long as its code works. After `messages.alarm_after_minutes` (5) there is an alarm and `/messages/summary` says since when nothing gets out. No parcel expires while its recipient has not heard of its code, for at most `grants.locked_holds_hours`, and once they hear they have `pickup.minimum_notice_hours`. Support never reads a code aloud: two people release the parcel. By USSD: not built |
| The answer to a buyer's report with photos is lost | The page asks what became of it. "Never" is a promise, because the late sending is refused, so the form comes back and is sent again. Until the server says one or the other, the page says that it does not know |
| The message reached nobody, or nobody knows whether a code did | A task `message_not_delivered` for support, with a last moment (`messages.take_over_minutes`). It ends by itself when a later message arrives |
| C | Queued in the outbox |

Budget: a code with no delivery report from any provider and no retrieval before the first handover attempt.

A report is a claim of the provider. One that says "delivered" and lies is not noticed by the server. Send test messages to phones of our own on each network, every day.

## 6. Track

Objective: status visible within 2 minutes of the event reaching the server; age always shown.

| Lost | Behaviour |
|---|---|
| N at a field device | Last known status with "as of" time |
| C | Public page unavailable; USSD and SMS status unavailable; handovers unaffected |

Under overload, tracking and reports are shed before handover and payment (C43).

## 7. Book

Objective: a seller can always record an intent to ship.

| Lost | Behaviour |
|---|---|
| N at the seller | The field app or portal stores a draft; no quote is promised until online |
| USSD session drops | Server-side state; resume or restart with no double booking (I63) |
| C | No bookings. Carriers and desks can still take walk-ins on paper waybills and key them in |

## 8. Whole platform

| Event | Response | Target |
|---|---|---|
| Cloud region lost | Restore from backup to a second region; devices carry on alone meanwhile and sync after | 4 hours, no event lost |
| Bad release | Halt the ring; devices on the old version keep working against the new API | Halt within 15 minutes of detection |
| City-wide power and network loss | All handovers continue from device state; no parcel expires; sync on return (C36) | No lost handover |

## 9. Drills

Each fallback is exercised on a schedule so it does not rot (research 07: unused fallbacks hide faults).

| Drill | How often | What is checked |
|---|---|---|
| Offline day: field devices and one locker with data off | Monthly | Zero lost handovers; sync lag; conflicts |
| SMS provider kill | Monthly | Failover time; codes delivered |
| Payment pending: callbacks dropped | Monthly | Unknowns settled; no release; no double prompt |
| Paper day at one desk | Quarterly | Manifest keyed in; discrepancies found |
| Region restore | Quarterly | Recovery time; events intact |
| Ring halt and rollback | Each release | Halt works; old versions healthy |
