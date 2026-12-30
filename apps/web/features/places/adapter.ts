import type { ApiClient } from "../../lib/api/client";
import { ApiFailure } from "../../lib/api/failure";
import { type StaffApi, staffApi } from "../../lib/api/staffApi";
import { moneyFromApi } from "../../lib/format/amount";
import { DEFAULT_TIME_ZONE } from "../../lib/format/defaults";
import type { Place, PlaceDetails, PlacesPort } from "./port";

const PAGE_SIZE = 25;
const HELD_SHOWN = 50;
const CENTS = 100;

type PlaceDto = Awaited<ReturnType<StaffApi["places"]>>["items"][number];

const minutes = (time: string) => time.slice(0, 5);

const placeOf = (item: PlaceDto): Place => ({
  id: item.id,
  version: item.version,
  name: item.name,
  shortName: item.location_code,
  kind: item.kind,
  status: item.status,
  address: item.address,
  landmark: item.landmark,
  area: item.area,
  lastHeardAt: item.last_contact_at === null ? null : Date.parse(item.last_contact_at),
});

const isNotThere = (error: unknown) =>
  error instanceof ApiFailure && error.isRefusal && error.problem.status === 404;

export interface PlaceReader {
  /** Whether this person answers requests to open a place. */
  seesRequests: boolean;
}

export function placesAdapter(api: ApiClient, { seesRequests }: PlaceReader): PlacesPort {
  const staff = staffApi(api);
  return {
    list: async ({ status, kind }, cursor, signal) => {
      const page = await staff.places(
        { limit: PAGE_SIZE, cursor, ...(status ? { status } : {}), ...(kind ? { kind } : {}) },
        signal,
      );
      return {
        asOf: Date.parse(page.as_of),
        places: page.items.map(placeOf),
        nextCursor: page.next_cursor,
      };
    },
    load: async (placeId, signal) => {
      const orNull = <Value>(asked: Promise<Value>) =>
        asked.catch(() => {
          signal.throwIfAborted();
          return null;
        });
      const place = await staff.place(placeId, signal);
      const [space, hours, terms, requests, held] = await Promise.all([
        orNull(staff.occupancy(placeId, signal)),
        orNull(staff.openingHours(placeId, signal)),
        // The place was just read, so "not found" here means that nothing was agreed yet.
        staff.terms(placeId, signal).catch((error: unknown) => {
          signal.throwIfAborted();
          return isNotThere(error) ? ("none" as const) : null;
        }),
        seesRequests
          ? orNull(staff.openings({ location_id: placeId, status: "open", limit: 1 }, signal))
          : null,
        place.status === "draining"
          ? orNull(staff.holds(placeId, { limit: HELD_SHOWN }, signal))
          : null,
      ]);
      const waiting = requests?.items.find((one) => one.still_applies);
      const details: PlaceDetails = {
        ...placeOf(place),
        asOf: Date.parse(place.as_of),
        can: {
          takesPayment: place.capabilities.takes_counter_payment ?? false,
          checksId: place.capabilities.checks_id ?? false,
          prints: place.capabilities.has_printer ?? false,
          letsBuyerLook: place.capabilities.inspection_allowed ?? false,
        },
        biggest: {
          lengthMm: place.max_parcel.length_mm,
          widthMm: place.max_parcel.width_mm,
          heightMm: place.max_parcel.height_mm,
          weightG: place.max_parcel.weight_g,
        },
        position: place.position,
        space: space && {
          reserved: space.reserved,
          here: space.occupied,
          evidence: space.evidence,
          most: space.max_parcels,
        },
        schedule: hours && {
          weekly: hours.schedule.weekly.map(({ weekday, hours: open }) => ({
            weekday,
            opens: minutes(open.opens),
            closes: minutes(open.closes),
          })),
          days: hours.schedule.exceptions.map(({ on_date, hours: open }) => ({
            date: on_date,
            hours: open && { opens: minutes(open.opens), closes: minutes(open.closes) },
          })),
        },
        terms:
          terms === null
            ? null
            : terms === "none"
              ? { state: "none" }
              : {
                  state: "agreed",
                  version: terms.version,
                  terms: {
                    commission: moneyFromApi(
                      terms.agreed.commission.amount,
                      terms.agreed.commission.currency,
                    ),
                    mostParcels: terms.agreed.max_parcels,
                    mostDays: terms.agreed.max_hold_days,
                    from: terms.agreed.effective_from,
                  },
                },
        waitingRequestId: waiting?.id ?? null,
        held: held && {
          items: held.items.map(({ parcel_id, kind, created_at }) => ({
            parcelId: parcel_id,
            kind,
            since: Date.parse(created_at),
          })),
          hasMore: held.next_cursor !== null,
        },
      };
      return details;
    },
    areas: async (signal) => (await staff.areas(signal)).items,
    add: async (place, key) => {
      const made = await staff.addPlace(
        {
          kind: place.kind,
          location_code: place.shortName,
          name: place.name,
          address: place.address,
          landmark: place.landmark || null,
          area: place.area,
          position: place.position,
          timezone: DEFAULT_TIME_ZONE,
          max_parcel: {
            length_mm: place.biggest.lengthMm,
            width_mm: place.biggest.widthMm,
            height_mm: place.biggest.heightMm,
            weight_g: place.biggest.weightG,
          },
          capabilities: {
            takes_counter_payment: place.can.takesPayment,
            checks_id: place.can.checksId,
            has_printer: place.can.prints,
            inspection_allowed: place.can.letsBuyerLook,
          },
        },
        key,
      );
      return { placeId: made.id };
    },
    setHours: ({ placeId, version, schedule }, key) =>
      staff.setOpeningHours(
        placeId,
        {
          version,
          weekly: [...schedule.weekly],
          exceptions: schedule.days.map(({ date, hours }) => ({ on_date: date, hours })),
        },
        key,
      ),
    setTerms: ({ placeId, version, terms }, key) =>
      staff.setTerms(
        placeId,
        {
          version,
          commission_per_parcel: (terms.commission.minor / CENTS).toFixed(2),
          currency: terms.commission.currency,
          max_parcels: terms.mostParcels,
          max_hold_days: terms.mostDays,
          effective_from: terms.from,
        },
        key,
      ),
    open: ({ placeId, version }, key) => staff.openPlace(placeId, { version }, key),
    askToOpen: async ({ placeId, version, reason }, key) => ({
      requestId: (await staff.askOpening(placeId, { version, reason }, key)).id,
    }),
    close: ({ placeId, version }, key) => staff.closePlace(placeId, { version }, key),
    reportFault: ({ placeId, version }, key) => staff.reportFault(placeId, { version }, key),
    clearFault: ({ placeId, version }, key) => staff.clearFault(placeId, { version }, key),
  };
}
