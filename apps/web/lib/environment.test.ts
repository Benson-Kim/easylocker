import { expect, test } from "vitest";

import { describeEnvironment } from "./environment";

test("labels non-production builds", () => {
  expect(describeEnvironment("development")).toBe("Development build");
  expect(describeEnvironment("production")).toBe("Production");
});
