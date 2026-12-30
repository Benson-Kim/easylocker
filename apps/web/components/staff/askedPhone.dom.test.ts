// @vitest-environment happy-dom
import { act, cleanup, render, screen } from "@testing-library/react";
import { createElement } from "react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { parcelStory } from "../../features/staff-parcel/adapter";
import type { ApiClient } from "../../lib/api/client";
import { button, lost, press, refused } from "../../lib/testing/page";
import { staffElement, type StaffTesting } from "../../lib/testing/staff";

import { AskedPhone, type ReadContact } from "./AskedPhone";

const read = vi.fn<ReadContact>();
const open = (options: StaffTesting = {}) =>
  render(staffElement(createElement(AskedPhone, { parcelId: "p", read }), options));
const NUMBER = "0700 000 412";

beforeEach(() => vi.resetAllMocks());
afterEach(cleanup);

test("nothing is read before the press, and the page says that the press is recorded", async () => {
  open();
  await act(() => new Promise((resolve) => setTimeout(resolve, 50)));
  expect(read).not.toHaveBeenCalled();
  expect(screen.getByText("Showing it is put on record with your name.")).toBeTruthy();
  read.mockResolvedValue({ phone: "+254700000412", email: null });
  await press(button("Show the number"));
  expect(await screen.findByText(NUMBER)).toBeTruthy();
  expect(screen.getByText("On record: you looked at this number.")).toBeTruthy();
  expect(read).toHaveBeenCalledExactlyOnceWith("p", expect.any(AbortSignal));
});

test("hiding and showing again is one look, not two", async () => {
  open();
  read.mockResolvedValue({ phone: "+254700000412", email: "a@example.test" });
  await press(button("Show the number"));
  await press(button("Hide the number"));
  expect(screen.queryByText(NUMBER)).toBeNull();
  await press(button("Show the number"));
  expect(screen.getByText(/a@example\.test/)).toBeTruthy();
  expect(read).toHaveBeenCalledTimes(1);
});

test("too many: says when to go on, and asks again only at the next press", async () => {
  open();
  read.mockRejectedValue(refused(429, "too_many_parcels", { retryAt: Date.now() + 60_000 }));
  await press(button("Show the number"));
  expect(await screen.findByText(/Ask a colleague to call\. You can go on/)).toBeTruthy();
  await act(() => new Promise((resolve) => setTimeout(resolve, 50)));
  expect(read).toHaveBeenCalledTimes(1);
});

test("a lost answer shows no number, and the network has to be there", async () => {
  open();
  read.mockRejectedValue(lost());
  await press(button("Show the number"));
  expect(await screen.findByText(/^We could not get the number/)).toBeTruthy();
  cleanup();
  open({ online: false });
  expect(button("Show the number").hasAttribute("disabled")).toBe(true);
});

test("reading a parcel never asks for the number", async () => {
  const asked: string[] = [];
  const api = {
    parcel: () => Promise.reject(lost()),
    read: (path: string) => {
      asked.push(path);
      return Promise.reject(lost());
    },
  } as unknown as ApiClient;
  const reader = { seesCodes: true, seesProblems: true };
  await parcelStory(api, reader, "p", new AbortController().signal).catch(() => null);
  expect(asked.length).toBeGreaterThan(0);
  expect(asked.filter((path) => path.includes("contact"))).toEqual([]);
});
