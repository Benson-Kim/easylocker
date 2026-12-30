# Approvals: design

Some steps take two people. This feature records that two different people agreed to one step on one record, each in their own session. The feature that takes the step uses the approval and never takes anyone's word for who agreed.

| Command | From | To | Refused |
|---|---|---|---|
| `ask` | none | `open` | Someone already asked for the same |
| `approve` | `open` | `approved` | For the person who asked; after `expires_at` |
| `decline` | `open` | `declined` | After `expires_at` |
| `use` | `approved` | `used` | For another step or record, a second time, after `expires_at` |
| `ask` again, when nobody decided in time | `open` | `lapsed` | |

The person who asks is the first of the two. `decided_by` is the second.

## Who may approve

`approvals.decide`, and the permission of the step itself. A step a person may not take is not shown to them either.

| Kind | About | Permission | Used by |
|---|---|---|---|
| `extra_code` | An access grant | `access_grants.manage` | Access grants, for a code past the limit |
| `take_custody` | A parcel | `custody.take`, which operations hold | The custody applier, when an operations device reports `TAKE_CUSTODY` |
| `accept_hand_over` | A custody exception | `custody_exceptions.resolve` | Custody, for a hand-over without a checked code |
| `correct_holder` | A custody correction | `custody_exceptions.resolve` | Custody, when it is applied |
| `change_recipient_phone` | A change of a number | `recipient_phones.change` | Number changes, when it starts |

To add a kind: add it to `ApprovalKind`, give it a permission in `policy.NEEDED`, and widen the `kind` check in a migration.

## Rules

| Rule | Held by |
|---|---|
| Two different people | `Approval.approve`; CHECK `two_people` |
| One use | `Approval.use` in the transaction of the step, under the row's lock. If the step fails, the approval is not spent |
| One open request for one step on one record | Partial unique index `uq_approval_open` |
| Someone who lost the permission since does not count | For every kind, both people are looked up again when it is used: still staff, not disabled, and still with both permissions (`Standing`, answered by `staff_hold` of identity) |
| Nobody approves for someone else | Every command takes the person from the session |

`approvals.valid_hours` (72) counts from the request. It is as long as a device may be without network.

The reason is typed text. It stays on the approval and never enters the audit trail. `subject_id` is not checked when someone asks: an approval for a record that does not exist can never be used.

## Left for later

- Nobody is told that a request waits. Staff find it in `GET /approvals?status=open`.
- Opening a location without its records has its own request in the locations feature, which also remembers the version of the location.

Who asks and who approves have no part in the parcel it is about (`own_parcel`). Approvals know no parcel, so the kernel's `is_own` answers for the subject.
