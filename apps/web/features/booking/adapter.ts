import type { ApiClient } from "../../lib/api/client";
import { ApiFailure } from "../../lib/api/failure";
import { unreachable } from "../../lib/api/problem";
import type { Problem } from "../../lib/api/problem";
import type { Clock } from "../../lib/clock/ClockProvider";
import { moneyFromApi } from "../../lib/format/amount";
import {
  type BookingPort,
  type BookingRequest,
  ORGANISATION_CHANGED,
  type PriceChange,
  type SavedRecipient,
  type ServiceCode,
} from "./port";

const PLACES_PER_PAGE = 10;
const RECIPIENTS_SHOWN = 10;

const services = {
  same_day: "SAME_DAY",
  next_day: "NEXT_DAY",
  standard: "STANDARD",
} as const satisfies Record<string, ServiceCode>;

type RecipientDto = Omit<Awaited<ReturnType<ApiClient["saveRecipient"]>>, "as_of">;
type BookingDto = Parameters<ApiClient["bookParcel"]>[0];

function savedRecipient({ id, version, name, phone, email }: RecipientDto): SavedRecipient {
  return { id, version, name, phone, email };
}

function bookingBody(request: BookingRequest): BookingDto {
  const { quote, destination, recipient, size } = request;
  return {
    quote_id: quote.quoteId,
    option_id: quote.optionId,
    destination:
      destination.kind === "DOOR"
        ? { kind: destination.kind, address_id: destination.id }
        : { kind: destination.kind, location_id: destination.id },
    recipient: {
      name: recipient.name,
      phone: { number: recipient.phone, confirmation: recipient.phoneAgain },
      email: recipient.email,
    },
    size: {
      length_mm: size.lengthMm,
      width_mm: size.widthMm,
      height_mm: size.heightMm,
      weight_g: size.weightG,
    },
    contents: request.contents,
    declared_value: request.declaredValue,
    refused_goods: {
      list_version: request.refusedGoods.listVersion,
      contains: [...request.refusedGoods.contains],
    },
    drop_off_location_id: request.dropOffId,
    accepts_prohibited_items_rule: request.acceptsRule,
    pay_on_delivery: request.payOnDelivery,
  };
}

/** The active organisation lives in the session, so another tab can change it under this one. */
async function requireOrganisation(api: ApiClient, organisationId: string, clock: Clock) {
  const session = await api.session(new AbortController().signal);
  if (session.active_organisation_id === organisationId) return;
  const problem: Problem = {
    ...unreachable(),
    recognised: true,
    status: 409,
    code: ORGANISATION_CHANGED,
  };
  throw new ApiFailure(problem, clock());
}

export function bookingAdapter(api: ApiClient, organisationId: string, clock: Clock): BookingPort {
  return {
    areas: async (signal) => (await api.areas(signal)).items.map(({ name }) => name),
    refusedGoods: async (signal) => {
      const { list_version, categories } = await api.refusedGoods(signal);
      return { version: list_version, categories };
    },
    takesPayOnDelivery: async (signal) => (await api.till(signal)).pay_on_delivery_available,
    collectionAddress: async (signal) => {
      try {
        const { version, address } = await api.collectionAddress(signal);
        const { area, text, landmark } = address;
        return { version, area: area ?? "", text, landmark };
      } catch (error) {
        if (error instanceof ApiFailure && error.problem.code === "not_found") {
          return null;
        }
        throw error;
      }
    },
    setCollectionAddress: async ({ version, area, text, landmark }, key) => {
      // Two writes under one intent: a repeat finds the same address again and points to it once.
      const { id } = await api.enterAddress({ area, text, landmark }, `${key}-address`);
      await api.setCollectionAddress({ version, address_id: id }, key);
    },
    quote: async ({ fromArea, to, size }, signal) => {
      const answer = await api.quote(
        {
          from_area: fromArea,
          ...("area" in to ? { to_area: to.area } : { location_id: to.placeId }),
          length_mm: size.lengthMm,
          width_mm: size.widthMm,
          height_mm: size.heightMm,
          weight_g: size.weightG,
        },
        signal,
      );
      return {
        asOf: Date.parse(answer.as_of),
        options: answer.options.map((option) => ({
          quote: { quoteId: answer.quote_id, optionId: option.id },
          service: services[option.service],
          total: moneyFromApi(option.total.amount, option.total.currency),
          lines: option.lines.map(({ kind, amount }) => ({
            kind,
            amount: moneyFromApi(amount.amount, amount.currency),
          })),
          expiresAt: Date.parse(option.expires_at),
        })),
        missing: answer.missing.map(({ service, reason }) => ({
          service: service ? services[service] : null,
          reason,
        })),
      };
    },
    places: async ({ kind, area, cursor }, signal) => {
      const answer = await api.destinations(
        {
          kind: kind === "LOCKER" ? "locker" : "point",
          area: area || null,
          cursor,
          limit: PLACES_PER_PAGE,
        },
        signal,
      );
      return {
        asOf: Date.parse(answer.as_of),
        nextCursor: answer.next_cursor,
        items: answer.items.map((item) => ({
          id: item.id,
          name: item.name,
          area: item.area,
          address: item.address,
          landmark: item.landmark,
          isOpenNow: item.open_now,
          limit: {
            lengthMm: item.max_parcel.length_mm,
            widthMm: item.max_parcel.width_mm,
            heightMm: item.max_parcel.height_mm,
            weightG: item.max_parcel.weight_g,
          },
          hours: item.schedule.weekly.map(({ weekday, hours }) => ({ weekday, ...hours })),
        })),
      };
    },
    recipients: async (search, signal) => {
      const answer = await api.recipients(
        { search: search || null, limit: RECIPIENTS_SHOWN },
        signal,
      );
      return {
        asOf: Date.parse(answer.as_of),
        nextCursor: answer.next_cursor,
        items: answer.items.map(savedRecipient),
      };
    },
    saveRecipient: async ({ name, phone, phoneAgain, email }, key) =>
      savedRecipient(
        await api.saveRecipient(
          { name, phone: { number: phone, confirmation: phoneAgain }, email },
          key,
        ),
      ),
    changeRecipient: async ({ id, version, name, phone, email }, key) =>
      savedRecipient(
        await api.changeRecipient(
          id,
          {
            version,
            ...(name === undefined ? {} : { name }),
            ...(phone ? { phone: { number: phone.number, confirmation: phone.again } } : {}),
            ...(email === undefined ? {} : { email }),
          },
          key,
        ),
      ),
    enterAddress: async ({ area, text, landmark }, key) =>
      (await api.enterAddress({ area, text, landmark }, key)).id,
    book: async (request, key) => {
      await requireOrganisation(api, organisationId, clock);
      const { id, tracking_number, price, contents_check_required, status } = await api.bookParcel(
        bookingBody(request),
        key,
      );
      return {
        parcelId: id,
        trackingNumber: tracking_number,
        status,
        needsContentsCheck: contents_check_required,
        total: moneyFromApi(price.total, price.currency),
      };
    },
  };
}

function money(value: unknown) {
  const { amount, currency } = (value ?? {}) as { amount?: unknown; currency?: unknown };
  return typeof amount === "string" && typeof currency === "string"
    ? moneyFromApi(amount, currency)
    : null;
}

/** What `price_changed` carries. Null when the answer came without it, as a repeated one does. */
export function priceChangeOf({ code, details }: Problem): PriceChange | null {
  if (code !== "price_changed") return null;
  const { quote_id: quoteId, option_id: optionId } = details;
  const before = money(details.before);
  const after = money(details.after);
  return typeof quoteId === "string" && typeof optionId === "string" && before && after
    ? { quote: { quoteId, optionId }, before, after }
    : null;
}

/** The newest saved recipient, from the answer to a change made on an old copy. */
export function recipientInClash({ clash }: Problem): SavedRecipient | null {
  if (!clash) return null;
  const { id, name, phone, email } = clash.values;
  return typeof id === "string" && typeof name === "string" && typeof phone === "string"
    ? { id, version: clash.version, name, phone, email: typeof email === "string" ? email : null }
    : null;
}
