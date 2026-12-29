import type { Clock, Signer } from "../offline/ports";
import { SIGNATURE_HEADER, signRequest } from "../offline/wire/deviceRequest";
import { type Answer, answered, NOT_AVAILABLE } from "../work/answer";
import type { PayToSeller } from "../work/ports";
import type { GoesTo, Leaving, ParcelDetail, ShopPort, ShopProblem } from "../work/shopPorts";
import { type ApiClient, type ApiRequest, bytesOf } from "./apiClient";
import { answerOf } from "./places";

interface CounterParcelItem {
  readonly parcel_id: string;
  readonly tracking_number: string;
  readonly first_name: string;
  readonly buyer_key: string;
  readonly contents: string | null;
  readonly place: "HERE" | "EXPECTED";
  readonly shelf: string | null;
  readonly last_day: string | null;
  readonly is_evidence: boolean;
  readonly is_sealed: boolean;
  readonly pay_on_delivery: { readonly amount: string; readonly currency: string } | null;
  readonly goes_to: GoesTo | null;
  readonly collector?: { readonly name: string; readonly since: string } | null;
  readonly leaves_with: {
    readonly rider: { readonly id: string; readonly first_name: string } | null;
    readonly carrier: string | null;
  } | null;
}

interface CounterParcelPage {
  readonly items: readonly CounterParcelItem[];
  readonly next_cursor: string | null;
}

interface PaymentHere {
  readonly amount: string;
  readonly currency: string;
  readonly payee: {
    readonly kind: PayToSeller["kind"];
    readonly number: string;
    readonly registered_name: string | null;
  } | null;
}

const PAGE = 100;
/** More than any shop has room for. A server that never stops must not keep the phone busy. */
const MOST_PAGES = 20;

export interface ShopServerOptions {
  readonly api: ApiClient;
  readonly placeId: string;
  readonly deviceId: string;
  readonly signer: Signer;
  readonly clock: Clock;
}

interface Listed {
  readonly parcels: readonly ParcelDetail[];
  readonly leaving: readonly Leaving[];
}

const moneyText = (amount: string, currency: string) => {
  const [whole = "", cents = ""] = amount.split(".");
  const grouped = whole.replace(/\B(?=(\d{3})+$)/g, ",");
  return `${currency} ${grouped}${/^0*$/.test(cents) ? "" : `.${cents}`}`;
};

const collectorOf = (collector: CounterParcelItem["collector"]) =>
  collector ? { name: collector.name, sinceMs: Date.parse(collector.since) } : null;

function detailOf(item: CounterParcelItem): ParcelDetail {
  const { pay_on_delivery: owed, last_day: lastDay } = item;
  return {
    parcelId: item.parcel_id,
    trackingNumber: item.tracking_number,
    person: item.first_name,
    personKey: item.buyer_key,
    contents: item.contents,
    place: item.place,
    shelf: item.shelf,
    lastDayMs: lastDay === null ? null : Date.parse(lastDay),
    owes: owed === null ? null : moneyText(owed.amount, owed.currency),
    isFeeDue: false,
    isKeptAsEvidence: item.is_evidence,
    isSealed: item.is_sealed,
    goesTo: item.goes_to,
    ...(item.collector === undefined ? {} : { named: collectorOf(item.collector) }),
  };
}

/** What one rider, or whoever comes from one carrier, is to fetch. No trip says when yet. */
function leavingOf(items: readonly CounterParcelItem[]): readonly Leaving[] {
  const groups = new Map<string, Leaving>();
  for (const { parcel_id: parcelId, leaves_with: next } of items) {
    if (next === null) continue;
    const id = next.rider?.id ?? next.carrier;
    if (id === null) continue;
    const { rider, carrier } = next;
    const group = groups.get(id) ?? {
      id,
      rider: rider === null ? null : { id: rider.id, name: rider.first_name },
      carrier,
      atMs: null,
      parcelIds: [],
    };
    groups.set(id, { ...group, parcelIds: [...group.parcelIds, parcelId] });
  }
  return [...groups.values()];
}

/** The shop's side of the server that this build names. One list answers two questions. */
export class ShopServer implements ShopPort {
  private asked: Promise<Answer<Listed>> | null = null;

  constructor(private readonly options: ShopServerOptions) {}

  async parcels(): Promise<Answer<readonly ParcelDetail[]>> {
    const list = await this.list();
    return list.state === "OK" ? answered(list.value.parcels, list.asOfMs) : list;
  }

  async leaving(): Promise<Answer<readonly Leaving[]>> {
    const list = await this.list();
    return list.state === "OK" ? answered(list.value.leaving, list.asOfMs) : list;
  }

  shelve(parcelId: string, shelf: string | null, key: string): Promise<Answer<true>> {
    return this.write("PUT", `/parcels/${parcelId}/shelf`, { shelf }, key, () => true as const);
  }

  notFound(parcelId: string, key: string): Promise<Answer<string>> {
    return this.report(parcelId, "NOT_FOUND", "", key);
  }

  found(parcelId: string, key: string): Promise<Answer<true>> {
    return this.write("POST", `/parcels/${parcelId}/found`, {}, key, () => true as const);
  }

  problem(
    parcelId: string,
    what: ShopProblem,
    words: string,
    key: string,
  ): Promise<Answer<string>> {
    return this.report(parcelId, what, words, key);
  }

  /** The record that the phone signs says it. Nothing more is asked of the server. */
  async notWanted(): Promise<Answer<true>> {
    return NOT_AVAILABLE;
  }

  async payTo(parcelId: string): Promise<Answer<PayToSeller | null>> {
    const { deviceId, signer } = this.options;
    const body = bytesOf({ device_id: deviceId, parcel_id: parcelId });
    const headers = { [SIGNATURE_HEADER]: await signRequest("pay-to", body, signer) };
    const path = "/pay-on-delivery/pay-to";
    const request = { method: "POST", path, body, headers, isAnonymous: true } as const;
    return this.ask(request, (said) => {
      const { amount, currency, payee } = said as PaymentHere;
      if (payee === null) return null;
      return {
        amount: moneyText(amount, currency),
        kind: payee.kind,
        number: payee.number,
        name: payee.registered_name ?? "",
      };
    });
  }

  private report(parcelId: string, what: string, words: string, key: string) {
    const body = { parcel_id: parcelId, what, words: words.trim() === "" ? null : words };
    return this.write("POST", "/reports", body, key, (said) => (said as { number: string }).number);
  }

  private list(): Promise<Answer<Listed>> {
    this.asked ??= this.read().finally(() => {
      this.asked = null;
    });
    return this.asked;
  }

  private async read(): Promise<Answer<Listed>> {
    const [here, expected] = await Promise.all([this.pages("HERE"), this.pages("EXPECTED")]);
    if (here.state !== "OK") return here;
    if (expected.state !== "OK") return expected;
    const parcels = [...here.value, ...expected.value].map(detailOf);
    return answered({ parcels, leaving: leavingOf(here.value) }, here.asOfMs);
  }

  private async pages(place: "HERE" | "EXPECTED"): Promise<Answer<readonly CounterParcelItem[]>> {
    const found: CounterParcelItem[] = [];
    let after = "";
    for (let page = 0; page < MOST_PAGES; page += 1) {
      const path = `/locations/${this.options.placeId}/parcels?place=${place}&limit=${PAGE}${after}`;
      const answer = await this.ask({ method: "GET", path }, (body) => body as CounterParcelPage);
      if (answer.state !== "OK") return answer;
      found.push(...answer.value.items);
      const { next_cursor: next } = answer.value;
      if (next === null) return answered(found, answer.asOfMs);
      after = `&cursor=${encodeURIComponent(next)}`;
    }
    return { state: "FAILED", reference: null };
  }

  private write<Value>(
    method: "PUT" | "POST",
    path: string,
    body: object,
    idempotencyKey: string,
    read: (body: unknown) => Value,
  ): Promise<Answer<Value>> {
    const at = `/locations/${this.options.placeId}${path}`;
    return this.ask({ method, path: at, body: bytesOf(body), idempotencyKey }, read);
  }

  /** An older server has no such address, and says so in the words of its router. */
  private async ask<Value>(
    request: ApiRequest,
    read: (body: unknown) => Value,
  ): Promise<Answer<Value>> {
    const { api, clock } = this.options;
    const result = await api.send(request);
    if (result.state === "PROBLEM") {
      const { status, message } = result.problem;
      const isNoRoute = status === 404 && message === "Not Found";
      if (isNoRoute || status === 405) return NOT_AVAILABLE;
    }
    return answerOf(result, clock.nowMs(), read);
  }
}
