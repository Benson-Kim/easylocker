import { expect, test } from "vitest";

import { returnPath, signInHref } from "./returnPath";

test.each(["/parcels/abc", "/book?draft=1", "/money"])("%s is a page of ours", (path) => {
  expect(returnPath(path)).toBe(path);
});

test.each([
  "https://evil.example",
  "//evil.example",
  "/\\evil.example",
  "/\t/evil.example",
  "/.//evil.example",
  "javascript:alert(1)",
  "/api/session",
  "/sign-in?next=/x",
  "parcels",
  "",
  ["/money"],
  undefined,
])("%j leads to the start instead", (value) => {
  expect(returnPath(value)).toBe("/parcels");
});

test("the way back is kept in the address of the sign-in page", () => {
  expect(signInHref("/parcels/abc")).toBe("/sign-in?next=%2Fparcels%2Fabc");
  expect(signInHref("/parcels")).toBe("/sign-in");
});
