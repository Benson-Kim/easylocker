import { describe, expect, test, vi } from "vitest";

import { createApiClient } from "./client";
import { ApiFailure, describeFailure, manyParcels } from "./failure";
import { intentAfter, intentFor } from "./intent";
import { readProblem, unreachable } from "./problem";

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
  const kindOf = (status: number, code = "x") =>
    describeFailure(new ApiFailure({ ...unreachable(), recognised: true, status, code }, NOW), NOW)
      .kind;

  test("by what the person can do", () => {
    expect([401, 403, 404, 409, 429, 500].map((status) => kindOf(status))).toEqual([
      "signedOut",
      "noPermission",
      "notFound",
      "refused",
      "tooMany",
      "broken",
    ]);
    expect(describeFailure(new ApiFailure(unreachable(), NOW), NOW).kind).toBe("unreachable");
    expect(describeFailure(new Error("bug"), NOW).kind).toBe("broken");
  });

  test("and says when somebody who opened too many parcels can go on", () => {
    const failure = (code: string) =>
      new ApiFailure(
        { ...unreachable(), recognised: true, status: 429, code, retryAt: NOW + 9 },
        NOW,
      );
    expect(describeFailure(failure("too_many_parcels"), NOW).wait).toEqual({
      ...{ until: NOW + 9, isAboutParcels: true },
    });
    expect(manyParcels(failure("too_many_parcels"))).toEqual({ until: NOW + 9 });
    expect(manyParcels(failure("rate_limited"))).toBeNull();
  });
});

describe("the idempotency key", () => {
  let made = 0;
  const newKey = () => `key-${(made += 1)}`;
  const failure = (status: number, recognised = true) =>
    new ApiFailure({ ...unreachable(), recognised, status, code: "x" }, NOW);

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
