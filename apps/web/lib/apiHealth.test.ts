import { expect, test } from "vitest";

import { isApiLive } from "./apiHealth";

test("reads the liveness answer", () => {
  expect(isApiLive({ status: "ok" })).toBe(true);
  expect(isApiLive({ status: "not_ready" })).toBe(false);
});
