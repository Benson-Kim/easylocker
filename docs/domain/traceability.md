# Traceability: README to model, command and prompt

Every work item in `README.md`, in its order. "Entity" refers to `model.md`; "Command" to a handler the named prompt builds. Status: **Kept**, **Changed** (kept with a different shape, reason given), **Deferred** (behind a port or setting, not built now), **Dropped** (with the decision that dropped it).

## 1. Client management

| README work item | Status | Entity | Command | Prompt |
|---|---|---|---|---|
| Registration form, individual and legal entity, web and mobile | Changed: web only, built for phone browsers; no seller mobile app | `organisation`, `seller_profile`, `user` | `RegisterSeller` | P09, P11 |
| CNP/CUI uniqueness and duplicate check | Changed: identifier validator registry per country; Kenya first, CNP/CUI kept as a second entry (ADR 0001) | `organisation.tax_id_blind_index`, `country_rule` | `RegisterSeller` | P08, P09 |
| Profile CRUD API with audit logging | Kept | `organisation`, `audit_entry` | `UpdateOrganisation` | P09 |
| Document upload for legal entity verification | Kept | `document` | `UploadDocument`, `ReviewDocument` | P09 |
| Deactivation and reactivation | Kept | `organisation.status` | `SuspendOrganisation`, `ReactivateOrganisation` | P09 |
| Admin bulk import and export | Kept | — | `ImportOrganisations`, `ExportOrganisations` | P10 |
| Notification preference settings | Kept | `notification_preference` | `SetPreference` | P10, P11 |
| Store and retrieve communication preferences | Kept | `notification_preference` | — | P10 |
| Saved recipient templates | Kept | `saved_recipient` | `SaveRecipient` | P10 |

Data mapping notes: `client_code` → `organisation.code`; `cnp_cui` → encrypted tax id plus blind index; `active` → `status`.

## 2. Contract and locker management

| README work item | Status | Entity | Command | Prompt |
|---|---|---|---|---|
| Contract wizard, purchase versus lease | Changed: more kinds (point hosting, carrier service, seller plan, rider employment) (ADR 0004) | `contract` and detail tables | `DraftContract` | P12, P38 |
| Sub-detail tables logic | Kept | `contract_site_purchase`, `contract_site_lease`, `contract_terms` | — | P12 |
| Status workflow Draft → Active → Terminated | Kept, with pending signature and scheduled termination | `contract.status` | `SendForSignature`, `Activate`, `Terminate` | P12 |
| Digital signing integration | Deferred: upload of the signed PDF now; provider behind `SigningProvider` | `contract.signed_*`, `document` | `RecordSignature` | P12 |
| Termination and penalty calculation | Kept; formulas are settings | `setting`, `invoice_line` | `Terminate` | P12, P38 |
| Locker registration with GPS | Kept, generalised to locations | `location`, `locker_unit` | `RegisterLocation` | P13, P32 |
| Placement date validation | Kept | `location.placement_*` | `RegisterLocation` | P13 |
| Locker-contract linkage and status | Kept | `location.contract_id`, `location.status`, `capacity_hold`, `passing_parcel` | `ActivateLocation`, `DrainLocation` | P13, P14 |
| Operational status rules and alerts | Kept, with `OFFLINE` distinct from `FAULT` | `location.status`, `maintenance_ticket` | health monitor | P34, P39 |
| Locker payment methods | Changed: an attribute of the unit | `locker_unit.payment_methods` | `ConfigureLocker` | P32 |
| Compartment configuration (type, weight, volume) | Changed: three inner dimensions instead of litres (H05) | `compartment_type`, `compartment` | `ConfigureCompartments` | P32 |
| Composite key handling | Changed: UUID key with unique `(unit, number)` (H06) | `compartment` | — | P32 |
| Compartment status monitoring | Kept | `compartment.physical_state`, `capacity_hold` | — | P34, P39, P40 |

## 3. Parcel lifecycle

| README work item | Status | Entity | Command | Prompt |
|---|---|---|---|---|
| Parcel creation API and UI with validation | Kept | `parcel`, `parcel_leg` | `BookParcel` | P16, P27 |
| AWB generation | Kept as tracking number with check digit | `parcel.tracking_number` | `BookParcel` | P08, P16 |
| Weight and size compatibility | Kept | fit rule in `packages/rules` | quote and reserve | P08, P15 |
| Photo upload for evidence | Kept | `parcel_photo` | `AttachPhoto` | P16, P20 |
| Locker and compartment matching | Changed: quote offers door, point and locker options with open capacity | `location`, `capacity_hold` | `Quote` | P13, P15, P33 |
| Availability query with locking | Kept | `capacity_hold` | `ReserveCapacity` | P14, P33 |
| Reservation timeout | Changed: reserved at booking, runs out only while the seller has the parcel, kept from the collection until the arrival (H21) | `capacity_hold.expires_at` | `ReleaseExpiredHolds` | P14 |
| Courier app scan | Kept | `device_event`, `custody_event` | `COLLECT`, `DEPOSIT`, `TRANSFER` events | P20, P22 |
| Temporary access code and expiry | Kept; each device is sent the codes it has to check ahead of time | `access_grant`, `grant_batch` | `IssueGrant`, `Supplying` | P17, P18 |
| Placement confirmation with photo | Changed: needs door events; photo or occupancy by capability (H29) | `custody_event`, `parcel_photo` | apply `DEPOSIT` | P33 |
| Atomic parcel and compartment status update | Kept: one transaction in the custody applier | — | `CustodyApplier.apply` | P18 |
| Multi-channel notification service | Kept | `notification` | outbox subscribers | P24 |
| Templates per status | Kept, English and Swahili | templates | — | P24 |

Data mapping notes: `RECIPIENT.pickup_code_hash` → `access_grant` (H01, H02). `shipping_fee` is computed, never an input (H04). `refundable_value` → `cod_expected` and `cod_record` (ADR 0003). `locker_placement_datetime` split into hold, placement and deadline times (H08).

## 4. Pickup and returns

| README work item | Status | Entity | Command | Prompt |
|---|---|---|---|---|
| Pickup code validation at terminal or mobile | Kept; works offline; phone unlock needs the rotating on-screen code | `access_grant`, `device_event` | apply `HANDOVER` | P17, P21, P34 |
| Payment or refund flow during pickup | Changed: fee only; pay-on-delivery reconciled, not collected (ADR 0003) | `payment`, `release_entitlement`, `cod_record` | `RequestPayment`, `Answering` (confirm, dispute, waive) | P29, P30 |
| IoT unlock with manual override | Kept, with override rules (H23) | `unlock_command`, `override` | `Unlock`, `ManualRelease` | P32, P36 |
| Pickup confirmation and evidence | Kept | `custody_event`, `access_log` | — | P21, P34 |
| Scheduled expiry job | Kept, on `pickup_deadline` (H09), which a device clock cannot shorten below the shortest notice | `parcel`, `setting` | `ExpireParcels` | P35 |
| Automated return task | Kept. A seller's request plans one leg back at the rate card's price | `parcel_leg` (return), `job` | `RequestReturn`, `PlanReturn` | P16, P35 |
| Taking unclaimed goods into our care | Two people of operations approve in their own sessions | `approval`, `parcel` | `AskApproval`, apply `TAKE_CUSTODY` | P18, P35 |
| Multi-stage expiry notifications | Kept | `notification`, `setting` | reminders | P35 |
| Lost, damaged, cancelled workflows | Kept, through a decided claim | `case`, `claim` | `DecideClaim`, `CancelParcel` | P16, P37 |
| Refunds for exceptions | Kept, for platform fees | `payment` (direction out) | `Refund` | P31 |

## 5. Courier and fleet

| README work item | Status | Entity | Command | Prompt |
|---|---|---|---|---|
| Courier onboarding and profile | Kept, four engagement kinds (ADR 0010) | `rider_profile`, `compliance_record` | `OnboardRider` | P12, P46 |
| `salary` field | **Dropped** (H14, ADR 0010): payroll stays outside the platform | — | — | — |
| Parcel assignment dashboard | Kept. Until jobs exist operations name the rider of the next leg | `job`, `parcel_leg` | `OfferJob`, `AssignJob`, `GiveToRider` | P22, P47 |
| Vehicle registration and maintenance scheduling | Kept | `vehicle`, `maintenance_ticket` | `RegisterVehicle` | P46 |
| Service reminders from last service date | Kept | `vehicle.last_service_date` | reminder job | P46 |
| Start and end usage logging | Kept | `vehicle_usage` | `StartUsage`, `EndUsage` | P46 |
| Distance and fuel calculations | Kept | `vehicle_usage` | — | P46 |
| GPS route capture (optional) | **Deferred**: not built; handover positions and suggested-versus-followed order are recorded instead | `route_suggestion` | — | P23 |

## 6. Payments and finance

| README work item | Status | Entity | Command | Prompt |
|---|---|---|---|---|
| Payment gateway for contactless and card | Changed: M-Pesa first (ADR 0001, 0013); card behind the same port, **deferred** | `payment`, `payment_event` | `PaymentGateway` port | P28 |
| `refundable_value` handling | Changed (ADR 0003): paid to the seller's own till or Pochi number, recorded, never held | `cod_record`, `seller_profile` | `Expecting`, `Claiming`, `Answering`, `Chasing`, `PayeeCommands` | P29 |
| Payment status reconciliation job | Kept: status query for `UNKNOWN` | `payment` | `ResolveUnknownPayments` | P28 |
| Monthly lease invoices | Kept | `invoice`, `invoice_line` | `RunInvoices` | P38 |
| Late penalties and reminders | Kept; formulas are settings | `setting` | `ApplyPenalties` | P38 |
| Invoices, refunds, financial reports (outputs) | Kept | `settlement_statement`, read models | — | P31, P40 |

## 7. Access control and security

| README work item | Status | Entity | Command | Prompt |
|---|---|---|---|---|
| Secure code generation and validation | Kept; a code past the limit takes a check, and two people for goods of value | `access_grant`, `approval` | `IssueGrant`, `ReplaceCode`, `AskApproval`, verifier rule | P08, P17 |
| IoT integration layer for doors | Kept | `LockerGateway`, `unlock_command` | — | P32, P45 |
| Access log and event logging service | Kept | `access_log`, `device_event`, `parcel_event`, `audit_entry` | — | P06, P17, P18 |
| Audit report dashboard with filters | Kept | read models | — | P36 |

## 8. Notifications

| README work item | Status | Entity | Command | Prompt |
|---|---|---|---|---|
| Event-driven engine | Kept | `outbox`, `notification` | — | P06, P24 |
| SMS, email, push, in-app | Kept; USSD added; two SMS providers | `notification.channel` | sender ports | P24, P25, P27 |
| Preference-based routing | Kept | `notification_preference` | — | P24 |

## 9. Monitoring, reporting, maintenance

| README work item | Status | Entity | Command | Prompt |
|---|---|---|---|---|
| Real-time dashboard | Kept, with service objectives | read models | — | P40 |
| Financial, operational, utilisation reports | Kept | read models, `settlement_statement` | — | P31, P40 |
| Maintenance scheduling and logging | Kept | `maintenance_ticket` | `OpenTicket`, `CloseTicket` | P39 |

## 10. Administration

| README work item | Status | Entity | Command | Prompt |
|---|---|---|---|---|
| RBAC and user management UI | Kept; users and roles are real entities (H03) | `user`, `role`, `organisation_member` | `InviteUser`, `SetRole` | P07, P41 |
| Global settings | Kept | `setting` | `ChangeSetting` | P15, P41 |
| Payment gateway, IoT, external courier integrations | Kept: adapter status screens; external couriers join as carrier organisations or through adapters | ports | `TestConnection` | P41, P47 |

## 11. Summary of what is not built as written

| Item | Outcome | Decided in |
|---|---|---|
| Courier salary | Dropped | H14, ADR 0010 |
| Seller mobile app | Replaced by a phone-first web portal, share links and USSD | ADR 0008 |
| Card and contactless payments | Deferred behind `PaymentGateway` | ADR 0001, 0013 |
| E-signature provider | Deferred behind `SigningProvider` | ADR 0004 |
| GPS route capture | Deferred | ADR 0011 |
| `max_volume_liters` | Replaced by inner dimensions | H05 |
| Collecting and refunding `refundable_value` | Replaced by recording and reconciling | ADR 0003 |
| Compartment `RESERVED` / `OCCUPIED` statuses | Replaced by `capacity_hold` | H12 |

## 12. In the plan but not in the README

Custody chain and offline sync (P18); staffed points, desks and hubs (P13); door delivery, addressing and learned places (P22, P23); USSD (P25); manifests and paper fallback (P26); rate cards (P15); pay-on-delivery reconciliation (P29); support cases and custody exceptions (P37); compliance records (P12, P41); locker firmware (P45); courier workspace (P47).

## 13. Gaps found while tracing, now closed in the plan

| Gap | Fix |
|---|---|
| In-app notifications had no screen | Added to P27 |
| The custody-event machine in the plan lacked `PENDING` for events arriving out of order across devices | Added to plan section 3.4; defined in `custody.md` section 6 |
