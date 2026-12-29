import { type MyParcel, parseProblem } from "@easylocker/contracts";

import { clientAddress } from "../../lib/bff/clientAddress";
import type { ProxySettings } from "../../lib/bff/settings";
import {
  type ChosenAnswer,
  type CodeAnswer,
  codeFrom,
  collectionFrom,
  type CollectorAnswer,
  type ParcelAnswer,
  type MoreTimeAnswer,
  moreTimeFrom,
  parcelFrom,
  preferencesFrom,
  type PaymentAnswer,
  paymentFrom,
  refusalFrom,
  type SentAnswer,
  sentFrom,
  someoneFrom,
  stoppedBy,
} from "./fromServer";
import { notBuiltPort } from "./notBuilt";
import { type Match, RecipientFailure, type RecipientPort } from "./port";

/** The prefix makes browsers refuse it unless it is Secure, host-only and for every path. */
export const PARCEL_COOKIE = "__Host-parcel";
const ATTRIBUTES = "Path=/; HttpOnly; Secure; SameSite=Lax";
const KEPT_FOR_SECONDS = 30 * 24 * 60 * 60;
const TOKEN = /^[\w-]{20,100}$/;
const SECOND = 1000;

type Entered = MyParcel.OpenMyParcelMyParcelOpenPost.ResponseBody;
type Standing = MyParcel.HowFarThisBrowserIsMyParcelGet.ResponseBody;
type Asked = MyParcel.AskForTheWayInPastALockMyParcelPhoneChecksLockedNumberPost.ResponseBody;
type Glimpse = MyParcel.GlimpseMyParcelGlimpseGet.ResponseBody;

export interface ServerTools {
  request: Request;
  /** Read when the first call is made, because some pages make none. */
  settings: () => ProxySettings;
  fetch: typeof fetch;
  now: number;
  newKey: () => string;
  linkToken: string | null;
}

/** The second is a button pressed twice: the first press opened it. */
const linkAnswers = { link_not_found: false, response_not_kept: true } as const;

const WISHES = { refuse: "refuse", otherCollector: "other_collector", see: "see" } as const;
/** What this browser was allowed is over, so the page is read again. */
const CHANGED = [
  "open_your_parcel_first",
  "phone_check_needed",
  "digits_needed",
  "not_for_collecting",
];
const NO_WORD_FROM_THE_SERVER = [502, 504];

/** What the server refused, for the calls that have an answer for it. */
class Refused extends Error {
  constructor(
    readonly code: string,
    readonly status: number,
    readonly reference: string | null,
    readonly waitMs: number,
  ) {
    super(code);
  }
}

function tokenIn(request: Request): string | null {
  const cookies = (request.headers.get("cookie") ?? "").split(/;\s*/);
  const found = cookies.find((cookie) => cookie.startsWith(`${PARCEL_COOKIE}=`));
  const token = found?.slice(PARCEL_COOKIE.length + 1) ?? "";
  return TOKEN.test(token) ? token : null;
}

/**
 * Talks to the server for one visit of one browser. The token of the visit stays between this
 * server and the browser's cookie, where no script can read it.
 */
export function serverPort(tools: ServerTools) {
  const { request, fetch: send, now, newKey, linkToken } = tools;
  const before = tokenIn(request);
  let token = before;

  async function call<Body>(
    method: "GET" | "POST",
    path: string,
    body?: object,
    key = newKey(),
    mayRepeat = false,
  ): Promise<Body> {
    const settings = tools.settings();
    const isWrite = method === "POST";
    const headers = new Headers({ Accept: "application/json" });
    if (token) headers.set("Authorization", `Bearer ${token}`);
    if (isWrite) {
      headers.set("Content-Type", "application/json");
      headers.set("Idempotency-Key", key);
    }
    const address = clientAddress(request, settings.trustedProxies);
    if (address) headers.set("X-Forwarded-For", address);
    const target = new URL(settings.apiBaseUrl);
    target.pathname = `${target.pathname.replace(/\/$/, "")}/my-parcel${path}`;
    let response: Response;
    let bodyText: string;
    try {
      response = await send(target, {
        method,
        headers,
        body: isWrite ? JSON.stringify(body ?? {}) : null,
        redirect: "manual",
        cache: "no-store",
        signal: AbortSignal.timeout(isWrite ? settings.writeTimeoutMs : settings.readTimeoutMs),
      });
      bodyText = await response.text();
    } catch {
      throw new RecipientFailure(mayRepeat ? "noAnswer" : "failed");
    }
    const { status } = response;
    if (mayRepeat && NO_WORD_FROM_THE_SERVER.includes(status)) {
      throw new RecipientFailure("noAnswer");
    }
    if (!response.ok) {
      const { code, reference, recognised } = parseProblem({ status, bodyText });
      if (!recognised || status >= 500) throw new RecipientFailure("failed", reference);
      const wait = Number(response.headers.get("Retry-After"));
      throw new Refused(code, status, reference, Number.isFinite(wait) ? wait * SECOND : 0);
    }
    try {
      return JSON.parse(bodyText) as Body;
    } catch {
      throw new RecipientFailure("failed");
    }
  }

  /** A refusal that no page has words for is said as a failure, with its reference. */
  async function unlessRefused<Body, Known = never>(
    asked: Promise<Body>,
    known: (refused: Refused) => Known | null = () => null,
  ): Promise<Body | Known> {
    try {
      return await asked;
    } catch (reason) {
      if (!(reason instanceof Refused)) throw reason;
      const answer = known(reason);
      if (answer === null) throw new RecipientFailure("failed", reason.reference);
      return answer;
    }
  }

  /** Under the key of the press, so that pressing again after no answer does nothing twice. */
  async function press(path: string, key: string, body: object = {}): Promise<void> {
    await unlessRefused(call("POST", path, body, key, true), ({ code, status }) => {
      if (CHANGED.includes(code)) throw new RecipientFailure("changed");
      // Whatever is not possible any more is told by the page that is read next.
      return status === 409 || code === "asked_too_often" ? "seen" : null;
    });
  }

  /** What is not open here any more is looked for again. */
  const read = <Body>(path: string) =>
    unlessRefused<Body>(call<Body>("GET", path), ({ code }) => {
      if (code === "open_your_parcel_first" || code === "nothing_to_pay") {
        throw new RecipientFailure("changed");
      }
      return null;
    });

  async function matching(path: string, body: object): Promise<Match> {
    const answer = await unlessRefused(call<Entered>("POST", path, body), (refused) => {
      if (refused.code === "too_many_tries") {
        return { kind: "locked", until: now + refused.waitMs } as const;
      }
      if (refused.code === "open_your_parcel_first") throw new RecipientFailure("changed");
      return null;
    });
    if ("kind" in answer) return answer;
    if (answer.result === "no_match") {
      return { kind: "noMatch", triesLeft: answer.tries_left ?? 0 };
    }
    token = answer.visit_token ?? token;
    return { kind: "matched" };
  }

  const port: RecipientPort = {
    ...notBuiltPort,
    standing: async () => {
      if (!token) return "nobody";
      const answer = await unlessRefused(call<Standing>("GET", ""));
      const { standing, holds_the_phone } = answer;
      if (standing === "nobody") token = null;
      return standing === "owner" && holds_the_phone ? "holder" : standing;
    },
    openLink: async (key) => {
      if (!linkToken) return false;
      const answer = await unlessRefused(
        call<Entered>("POST", "/link", { link_token: linkToken }, key),
        ({ code }) => (code in linkAnswers ? linkAnswers[code as keyof typeof linkAnswers] : null),
      );
      if (typeof answer === "boolean") return answer;
      token = answer.visit_token ?? token;
      return true;
    },
    findParcel: ({ number, lastDigits }) => matching("/open", { number, digits: lastDigits }),
    proveItIsMe: ({ lastDigits }) => matching("/digits", { digits: lastDigits }),
    glimpse: async () => {
      const { as_of, progress } = await unlessRefused(call<Glimpse>("GET", "/glimpse"));
      return { asOf: Date.parse(as_of), progress };
    },
    askForProof: ({ wish, language }, key) =>
      press("/phone-checks", key, { wish: WISHES[wish], language }),
    proveThePhone: ({ code }) => matching("/phone-checks/answer", { code }),
    askToOpen: async (asked) => {
      const path = "/phone-checks/locked-number";
      const { check_token } = await unlessRefused(call<Asked>("POST", path, asked));
      return check_token;
    },
    openWithProof: ({ asked, code }) =>
      matching("/phone-checks/locked-number/answer", { check_token: asked, code }),
    refusal: async () => refusalFrom(await read<ParcelAnswer>("/parcel")),
    refuseParcel: (why, key) =>
      press("/refuse", key, { reason: why === "notOrdered" ? "NOT_ORDERED" : "CHANGED_MIND" }),
    someoneElse: async () =>
      someoneFrom(await read<ParcelAnswer>("/parcel"), await read<CollectorAnswer>("/collector")),
    allowSomeone: async (name, key) => {
      const answer = await unlessRefused(
        call("POST", "/collector", { name }, key, true).then(() => "saved" as const),
        ({ code, status }) => {
          if (code === "invalid_name") return "notAName" as const;
          if (status === 429) return "tooOften" as const;
          if (CHANGED.includes(code)) throw new RecipientFailure("changed");
          return null;
        },
      );
      return answer;
    },
    removeSomeone: (key) => press("/collector/remove", key),
    moreTime: async () =>
      moreTimeFrom(await read<ParcelAnswer>("/parcel"), await read<MoreTimeAnswer>("/more-time")),
    askForTime: (seen, key) =>
      unlessRefused(
        call("POST", "/more-time", { last_day: seen }, key, true).then(() => "given" as const),
        ({ code, status }) => {
          if (CHANGED.includes(code)) throw new RecipientFailure("changed");
          return status === 409 || status === 422 ? "changed" : null;
        },
      ),
    sellerPayment: async () =>
      paymentFrom(await read<ParcelAnswer>("/parcel"), await read<PaymentAnswer>("/payment")),
    sayPaid: (key) => press("/payment/said-paid", key),
    preferences: async () => preferencesFrom(await read<ChosenAnswer>("/preferences")),
    savePreferences: ({ language, wanted }, key) =>
      press("/preferences", key, { language, stopped: stoppedBy(wanted) }),
    sentMessages: async () => {
      if (!token) return null;
      const { standing } = await unlessRefused(call<Standing>("GET", ""));
      if (standing === "nobody" || standing === "link") return null;
      return sentFrom(await read<ParcelAnswer>("/parcel"), await read<SentAnswer>("/messages"));
    },
    parcel: async () => parcelFrom(await read<ParcelAnswer>("/parcel")),
    collection: async () => collectionFrom(await read<ParcelAnswer>("/parcel")),
    acceptParcel: (key) => press("/accept", key),
    denyRefusal: (key) => press("/not-refused", key),
    code: async () => codeFrom(await read<CodeAnswer>("/code")),
    sendCode: (key) => press("/code", key),
  };

  /** What the browser has to keep or forget after this visit. Null when nothing changed. */
  function cookie(): string | null {
    if (token === before) return null;
    return token
      ? `${PARCEL_COOKIE}=${token}; ${ATTRIBUTES}; Max-Age=${KEPT_FOR_SECONDS}`
      : `${PARCEL_COOKIE}=; ${ATTRIBUTES}; Max-Age=0`;
  }
  return { port, cookie };
}
