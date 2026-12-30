import { sha256Hex } from "../src/offline/crypto";
import type { Clock, TextFile } from "../src/offline/ports";
import type { Answers, Questions } from "@easylocker/contracts";

import { says } from "../src/offline/testing/says";
import { FakeServer } from "../src/offline/testing/server";
import type { EventBatch } from "../src/offline/wire/batch";
import { type GrantRecord, signGrantBatch } from "../src/offline/wire/grantBatch";
import { PLATFORM, sampleGrant, type SamplePurpose } from "../preview/sample/grants";
import { placeServer, sampleShopServer, SHOP } from "../preview/sample/shop";
import { sampleServer } from "../preview/sample/work";
import { answered } from "../src/work/answer";
import type { ServerWork } from "../src/work/ports";
import {
  atShop,
  demoDetails,
  demoNotices,
  demoShift,
  demoWork,
  LABELS,
  PAYS_SELLER,
} from "./world";

export const SIGN_IN_CODE = "123456";
export const SELLER_ANSWERS_AFTER_MS = 20_000;

const RIDER = { kind: "RIDER", id: "demo-rider" } as const;
const COUNTER = { kind: "LOCATION", id: SHOP.id } as const;
const VERIFIER_KEY = sha256Hex(new TextEncoder().encode("easylocker field demo"));
const DAY = 86_400_000;

/** What has to outlive the app. The phone keeps everything else itself. */
interface Remembered {
  readonly claimedAtMs: Readonly<Record<string, number>>;
  readonly collected: readonly string[];
  readonly ended: readonly string[];
  /** The phone was paired for the shop. */
  readonly isShop?: boolean;
}
const NOTHING: Remembered = { claimedAtMs: {}, collected: [], ended: [] };

interface Wanted {
  readonly number: number;
  readonly purpose: SamplePurpose;
  readonly parcelId: string;
}

/**
 * Stands in for the whole server, on the phone itself. The app speaks to it with the same signed
 * requests as to the real one, and nothing leaves the phone.
 */
export class DemoServer {
  private readonly logs = new Map<string, FakeServer>();
  private readonly armed = new Map<string, Set<number>>();
  private kept: Promise<Remembered>;

  constructor(
    private readonly clock: Clock,
    private readonly file: TextFile,
  ) {
    this.kept = file.read().then(
      (text) => (text === null ? NOTHING : (JSON.parse(text) as Remembered)),
      () => NOTHING,
    );
  }

  async startAgain(): Promise<void> {
    this.logs.clear();
    this.armed.clear();
    this.kept = Promise.resolve(NOTHING);
    await this.file.remove();
  }

  readonly fetch: typeof globalThis.fetch = async (address, request) => {
    const path = new URL(String(address)).pathname;
    const { body, headers } = request ?? {};
    const sent = body instanceof Uint8Array ? new TextDecoder().decode(body) : "null";
    if (path.startsWith("/locations")) return placeServer(String(address));
    const who = new Headers(headers).get("authorization")?.replace("Bearer ", "") ?? "";
    return this.answer(path, JSON.parse(sent) as Record<string, unknown> | null, who);
  };

  private async answer(
    path: string,
    sent: Record<string, unknown> | null,
    who: string,
  ): Promise<Response> {
    switch (path) {
      case "/sign-in/code-requests":
      case "/session/sign-out":
        return this.say("POST /session/sign-out", {});
      case "/sign-in/code":
        if (sent?.["code"] !== SIGN_IN_CODE) return new Response("{}", { status: 401 });
        return this.say("POST /sign-in/code", {
          token: String(sent["phone"]).slice(-3),
          expires_at: new Date(this.clock.nowMs() + 30 * DAY).toISOString(),
        });
      case "/session":
        return this.say(
          "GET /session",
          sessionOf(who) ?? {
            person: { id: RIDER.id, full_name: "Kevin Otieno" },
            organisations: [{ id: "demo-carrier", name: "Mwendo Carriers", roles: ["rider"] }],
            active_organisation_id: "demo-carrier",
          },
        );
      case "/devices": {
        const { publicKey } = sent?.["key"] as { readonly publicKey: string };
        await this.keep({ isShop: sent?.["locationId"] !== undefined });
        const { alg, publicKey: platform } = PLATFORM;
        return this.say("POST /devices", {
          deviceId: idFrom(publicKey),
          platformKey: { alg, publicKey: platform },
          verifierKey: VERIFIER_KEY,
        });
      }
      case "/device-events":
        return this.takeIn(sent as unknown as EventBatch);
      case "/device-grants":
        return this.arm(String(sent?.["device_id"]), Number(sent?.["held_through"]));
      case "/device-outcomes":
        return this.tell(sent as unknown as Questions["POST /device-outcomes"]);
      default:
        return new Response("{}", { status: 404 });
    }
  }

  private async takeIn(batch: EventBatch): Promise<Response> {
    const log = this.logs.get(batch.device_id) ?? new FakeServer();
    this.logs.set(batch.device_id, log);
    const { body } = await log.exchange(batch);
    const { claimedAtMs, collected, ended } = await this.kept;
    const claims = { ...claimedAtMs };
    const [taken, done] = [new Set(collected), new Set(ended)];
    for (const { kind, payload } of batch.events) {
      const parcelId = String(payload["parcel_id"]);
      if (kind === "COLLECT") taken.add(parcelId);
      if (kind === "HANDOVER") done.add(parcelId);
      if (kind === "PAYMENT_CLAIMED") claims[parcelId] ??= this.clock.nowMs();
    }
    const next = { claimedAtMs: claims, collected: [...taken], ended: [...done] };
    await this.keep(next);
    for (const { sequence } of batch.events) log.settle(sequence);
    const results = batch.events.map(
      ({ sequence }) => ({ sequence, outcome: "APPLIED", reason: null }) as const,
    );
    const answer = body as Partial<Answers["POST /device-events"]>;
    return this.say("POST /device-events", {
      ...answer,
      server_time_ms: this.clock.nowMs(),
      results,
    });
  }

  /** Everyone on the other side of a hand-off has recorded it too, in the sample day. */
  private tell(asked: Questions["POST /device-outcomes"]): Response {
    const log = this.logs.get(asked.log_of) ?? new FakeServer();
    return this.say("POST /device-outcomes", log.tells(asked, this.clock.nowMs()));
  }

  private async keep(change: Partial<Remembered>): Promise<void> {
    const next = { ...(await this.kept), ...change };
    this.kept = Promise.resolve(next);
    await this.file.write(JSON.stringify(next));
  }

  /** After a restart the same codes are sent once more, which changes nothing on the phone. */
  private async arm(deviceId: string, heldThrough: number): Promise<Response> {
    const sent = this.armed.get(deviceId) ?? new Set<number>();
    this.armed.set(deviceId, sent);
    const due = (await this.wanted()).filter(({ number }) => !sent.has(number));
    if (due.length === 0) {
      return this.say("POST /device-grants", {
        device_id: deviceId,
        device_status: "ACTIVE",
        batches: [],
        parcels: [],
      });
    }
    const me = (await this.kept).isShop ? COUNTER : RIDER;
    const arm: GrantRecord[] = [];
    for (const wanted of due) {
      const untilMs = this.clock.nowMs() + 3 * DAY;
      const window = { fromMs: this.clock.nowMs() - DAY, untilMs };
      arm.push(await sampleGrant({ ...wanted, ...window, me, verifierKey: VERIFIER_KEY }));
      sent.add(wanted.number);
    }
    const batch = { device_id: deviceId, batch_sequence: heldThrough + 1, arm, revoke: [] };
    return this.say("POST /device-grants", {
      device_id: deviceId,
      device_status: "ACTIVE",
      batches: [{ ...(await signGrantBatch(batch, PLATFORM)) }],
      parcels: LABELS.map(({ parcelId, trackingNumber }) => ({
        parcel_id: parcelId,
        tracking_number: trackingNumber,
      })),
    });
  }

  /** The code of a buyer who pays the seller comes only after the seller has answered. */
  private async wanted(): Promise<readonly Wanted[]> {
    const { claimedAtMs, isShop = false } = await this.kept;
    const now = this.clock.nowMs();
    return LABELS.flatMap(({ parcelId }, index): Wanted[] => {
      const collect = { number: 2 * index + 1, purpose: "COLLECT", parcelId } as const;
      const handOver = { number: 2 * index + 2, purpose: "HANDOVER", parcelId } as const;
      const claimed = claimedAtMs[parcelId];
      const isAnswered = claimed !== undefined && now >= claimed + SELLER_ANSWERS_AFTER_MS;
      const isOpen = !PAYS_SELLER.has(parcelId) || isAnswered;
      return [...(isShop ? [] : [collect]), ...(isOpen ? [handOver] : [])];
    });
  }

  private say<At extends keyof Answers>(address: At, body: Parameters<typeof says<At>>[1]) {
    return says(address, body, { headers: { Date: new Date(this.clock.nowMs()).toUTCString() } });
  }

  /** The operations that the real server does not have yet, answered from the sample day. */
  readonly work: ServerWork = (() => {
    const now = () => this.clock.nowMs();
    const sample = sampleServer(now);
    const shop = sampleShopServer(now).shop;
    if (shop === null) throw new Error("the sample day has a shop");
    return {
      ...sample,
      jobs: {
        ...sample.jobs,
        work: async () => {
          const { collected, ended } = await this.kept;
          const progress = { collected: new Set(collected), ended: new Set(ended) };
          return answered(demoWork(now(), progress), now());
        },
      },
      shift: {
        read: async () => answered(demoShift(now()), now()),
        step: async () => answered(demoShift(now()), now()),
      },
      shop: {
        ...shop,
        parcels: async () => {
          const { collected, ended } = await this.kept;
          const progress = { collected: new Set(collected), ended: new Set(ended) };
          return answered(demoDetails(now(), progress), now());
        },
        leaving: async () => answered([], now()),
      },
      notices: { list: async () => answered(demoNotices(now()), now()) },
    };
  })();
}

function sessionOf(ending: string): Parameters<typeof says<"GET /session">>[1] | null {
  const person = atShop(ending);
  if (person === null) return null;
  return {
    person: { id: person.id, full_name: person.name },
    organisations: [{ id: "demo-shop", name: SHOP.name, roles: ["point_staff"] }],
    active_organisation_id: "demo-shop",
  };
}

function idFrom(publicKey: string): string {
  const hash = sha256Hex(new TextEncoder().encode(publicKey));
  const parts = [hash.slice(0, 8), hash.slice(8, 12), `4${hash.slice(13, 16)}`];
  return [...parts, `8${hash.slice(17, 20)}`, hash.slice(20, 32)].join("-");
}
