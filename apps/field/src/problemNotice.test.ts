import { expect, test } from "vitest";

import { problemNotice } from "./problemNotice";

const problem = {
  recognised: true,
  status: 409,
  code: "conflict",
  message: "Reload and try again.",
  reference: "4f1c2d3e",
  fields: [],
};

test("shows the reference the user can quote", () => {
  expect(problemNotice(problem)).toBe("Reload and try again. Reference: 4f1c2d3e");
  expect(problemNotice({ ...problem, reference: null })).toBe("Reload and try again.");
});
