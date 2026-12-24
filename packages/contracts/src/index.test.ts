import { expect, test } from "vitest";

import { HEALTH_LIVE_PATH } from "./index";

test("liveness path matches the API route", () => {
  expect(HEALTH_LIVE_PATH).toBe("/health/live");
});
