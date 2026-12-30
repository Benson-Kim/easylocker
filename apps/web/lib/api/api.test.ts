import { describe, expect, test, vi } from "vitest";

import { createApiClient } from "./client";
import { ApiFailure, describeFailure } from "./failure";
import { intentAfter, intentFor } from "./intent";
import { type ProblemCode, readProblem, unreachable } from "./problem";

const NOW = 1_000_000;
const clock = () => NOW;

const errorBody = (error: object) =>
  JSON.stringify({ error: { code: "x", message: "m", reference: "E7K4MQ29", ...error } });
const failed = (status: number, body: string, headers: HeadersInit = {}) =>
  readProblem({ status, bodyText: body, headers: new Headers(headers), now: NOW });

describe("reading an error", () => {
  test("keeps fields, clash, role, details and the time to try again", () => {
    const clash = { version: 4, values: { name: "A" }, saved_at: null, saved_by: null };
    const fields = [{ location: ["body", "name"], kind: "missing", message: "required" }];
    const problem = failed(
      409,
      errorBody({ clash, fields, details: { status: "pending" }, given_by_role: "seller_admin" }),
      { "Retry-After": "90" },
    );
    expect(problem).toMatchObject({
      reference: "E7K4MQ29",
      clash,
      fields,
      details: { status: "pending" },
      givenByRole: "seller_admin",
      retryAt: NOW + 90_000,
    });
  });

  test.each(["", "<html>gateway</html>", "null", "[]", '{"error":"no"}', '{"error":{"code":1}}'])(
    "survives the body %j",
    (body) => {
      expect(failed(502, body)).toMatchObject({ recognised: false, clash: null, details: {} });
    },
  );

  test.each([
    ["clash", { clash: { version: "4", values: {} } }],
    ["details", { details: [1] }],
    ["given_by_role", { given_by_role: 7 }],
  ])("ignores a malformed %s", (_, error) => {
    expect(failed(409, errorBody(error))).toMatchObject({
      clash: null,
      details: {},
      givenByRole: null,
    });
  });
});

describe("telling failures apart", () => {
  const kindOf = (status: number, code: ProblemCode = "conflict") =>
    describeFailure(new ApiFailure({ ...unreachable(), recognised: true, status, code }, NOW), NOW)
      .kind;

  test("by what the person can do", () => {
    expect([401, 403, 404, 409, 500].map((status) => kindOf(status))).toEqual([
      "signedOut",
      "noPermission",
      "notFound",
      "refused",
      "broken",
    ]);
    expect(describeFailure(new ApiFailure(unreachable(), NOW), NOW).kind).toBe("unreachable");
    expect(describeFailure(new Error("bug"), NOW).kind).toBe("broken");
  });
});

describe("the idempotency key", () => {
  let made = 0;
  const newKey = () => `key-${(made += 1)}`;
  const failure = (status: number, recognised = true) =>
    new ApiFailure({ ...unreachable(), recognised, status, code: "conflict" }, NOW);

  test("stays the same for the same request and changes with it", () => {
    const first = intentFor(null, { a: 1 }, newKey);
    expect(intentFor(first, { a: 1 }, newKey)).toBe(first);
    expect(intentFor(first, { a: 2 }, newKey).key).not.toBe(first.key);
  });

  test("is kept while nobody knows whether it happened, and spent by an answer", () => {
    const intent = intentFor(null, {}, newKey);
    expect(intentAfter(intent, failure(0, false))).toBe(intent);
    expect(intentAfter(intent, failure(503))).toBe(intent);
    expect(intentAfter(intent, failure(409, false))).toBe(intent);
    expect(intentAfter(intent, failure(409))).toBeNull();
  });
});

describe("the client", () => {
  const answering = (body: string, init: ResponseInit = {}) =>
    vi.fn<typeof fetch>(async () => new Response(body, init));
  const signal = () => new AbortController().signal;

  test("talks to this site only and repeats list filters", async () => {
    const fetch = answering('{"items":[]}');
    await createApiClient({ fetch, clock }).parcels(
      { status: ["BOOKED", "READY"], search: "a&b", cursor: null },
      signal(),
    );
    const [url, init] = fetch.mock.calls[0] ?? [];
    expect(url).toBe("/api/parcels?status=BOOKED&status=READY&search=a%26b");
    expect(init).toMatchObject({ credentials: "same-origin", cache: "no-store" });
  });

  test("sends the key with every write", async () => {
    const fetch = answering("{}");
    await createApiClient({ fetch, clock }).signOut("key-of-sign-out");
    expect(new Headers(fetch.mock.calls[0]?.[1]?.headers).get("Idempotency-Key")).toBe(
      "key-of-sign-out",
    );
  });

  test("an id from the address bar cannot change the path", async () => {
    const fetch = answering("{}");
    await createApiClient({ fetch, clock }).parcel("../session?x=1", signal());
    expect(fetch.mock.calls[0]?.[0]).toBe("/api/parcels/..%2Fsession%3Fx%3D1");
  });

  test("no network and an unreadable answer both mean the outcome is unknown", async () => {
    const down = vi.fn<typeof fetch>(() => Promise.reject(new TypeError("down")));
    for (const fetch of [down, answering("<html>")]) {
      const error = await createApiClient({ fetch, clock })
        .signOut("k")
        .catch((e: unknown) => e);
      expect(error).toBeInstanceOf(ApiFailure);
      expect((error as ApiFailure).isRefusal).toBe(false);
    }
  });

  test("giving up on a page is not reported as a failure", async () => {
    const controller = new AbortController();
    const fetch = vi.fn<typeof globalThis.fetch>(() => {
      controller.abort();
      return Promise.reject(new DOMException("gone", "AbortError"));
    });
    const reading = createApiClient({ fetch, clock }).session(controller.signal);
    await expect(reading).rejects.not.toBeInstanceOf(ApiFailure);
  });
});

describe("a page that shows one organisation while another is open", () => {
  const refused = () => new Response(errorBody({ code: "organisation_changed" }), { status: 409 });
  const shownAs = (fetch: typeof globalThis.fetch, whenBack = async () => undefined) => {
    const onChanged = vi.fn();
    const shown = { id: "organisation-a", onChanged, whenBack };
    return { api: createApiClient({ fetch, clock, shown }), onChanged };
  };
  const headerOf = (call: Parameters<typeof fetch> | undefined) =>
    new Headers(call?.[1]?.headers).get("X-Expected-Organisation");

  test("every call names the organisation, and a client without one names none", async () => {
    const fetch = vi.fn<typeof globalThis.fetch>(async () => Response.json({}));
    const { api } = shownAs(fetch);
    await api.setTill({ version: 1, till: "600600" }, "key-1");
    await api.till(new AbortController().signal);
    await createApiClient({ fetch, clock }).switchOrganisation("organisation-b", "key-2");
    expect(fetch.mock.calls.map(headerOf)).toEqual(["organisation-a", "organisation-a", null]);
    expect(new Headers(fetch.mock.calls[0]?.[1]?.headers).get("Idempotency-Key")).toBe("key-1");
  });

  test("a refused write is said once and never sent again", async () => {
    const fetch = vi.fn<typeof globalThis.fetch>(async () => refused());
    const { api, onChanged } = shownAs(fetch);
    await expect(api.setTill({ version: 1, till: "600600" }, "key-1")).rejects.toThrow(
      "organisation_changed",
    );
    expect(fetch).toHaveBeenCalledOnce();
    expect(onChanged).toHaveBeenCalledOnce();
  });

  test("a read waits for the way back, then asks again", async () => {
    const fetch = vi
      .fn<typeof globalThis.fetch>(async () => Response.json({ till: "000012" }))
      .mockResolvedValueOnce(refused());
    let goBack: (value: undefined) => void = () => undefined;
    const back = new Promise<undefined>((resolve) => {
      goBack = resolve;
    });
    const { api } = shownAs(fetch, () => back);
    const answer = api.till(new AbortController().signal);
    await new Promise((resolve) => setTimeout(resolve, 0));
    expect(fetch).toHaveBeenCalledOnce();
    goBack(undefined);
    expect(await answer).toEqual({ till: "000012" });
  });

  test("the key stays with the request nobody looked at", () => {
    const intent = intentFor(null, { till: "1" }, () => "key-1");
    const failure = (code: ProblemCode) =>
      new ApiFailure({ ...unreachable(), recognised: true, status: 409, code }, NOW);
    expect(intentAfter(intent, failure("organisation_changed"))).toBe(intent);
    expect(intentAfter(intent, failure("stale_version"))).toBeNull();
  });
});
