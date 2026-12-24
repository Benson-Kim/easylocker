import { expect, test } from "vitest";

import type { ErrorBody } from "./generated/types.gen";
import { parseProblem } from "./problem";

const validationBody = {
  error: {
    code: "validation_failed",
    message: "Some of the information sent is not valid.",
    reference: "E9TR 4K7M",
    fields: [{ location: ["body", "lines", 0, "title"], kind: "missing", message: "Required" }],
  },
} satisfies ErrorBody;

const withError = (changes: Record<string, unknown>) =>
  JSON.stringify({ error: { ...validationBody.error, ...changes } });

test("reads the API's error body", () => {
  expect(parseProblem({ status: 422, bodyText: JSON.stringify(validationBody) })).toEqual({
    recognised: true,
    status: 422,
    ...validationBody.error,
  });
});

test("accepts an error without field problems", () => {
  const bodyText = withError({ fields: undefined });
  expect(parseProblem({ status: 409, bodyText }).fields).toEqual([]);
});

test("drops malformed field problems and keeps the rest", () => {
  const [good] = validationBody.error.fields;
  const bodyText = withError({ fields: [null, { location: "body" }, good, { ...good, kind: 3 }] });
  expect(parseProblem({ status: 422, bodyText }).fields).toEqual([good]);
});

test.each([undefined, null, "", "unknown", 12])(
  "falls back to the request id when the reference is %j",
  (reference) => {
    const bodyText = withError({ reference });
    expect(parseProblem({ status: 500, bodyText, requestId: "req-12345678" }).reference).toBe(
      "req-12345678",
    );
    expect(parseProblem({ status: 500, bodyText }).reference).toBeNull();
  },
);

test.each([
  "",
  "<html>Bad gateway</html>",
  "null",
  "[]",
  '"text"',
  '{"detail":"Not Found"}',
  '{"error":null}',
  '{"error":"refused"}',
  '{"error":{"code":"conflict"}}',
  '{"error":{"code":1,"message":"no"}}',
])("marks %j as not from the API", (bodyText) => {
  expect(parseProblem({ status: 502, bodyText, requestId: "req-12345678" })).toEqual({
    recognised: false,
    status: 502,
    code: "unrecognised_response",
    message: "Something went wrong. Try again shortly.",
    reference: "req-12345678",
    fields: [],
  });
});
