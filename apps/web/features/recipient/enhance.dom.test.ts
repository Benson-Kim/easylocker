// @vitest-environment happy-dom
import { fireEvent } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { enhance } from "./enhance";

const page = `
  <div data-offline hidden tabindex="-1">You are offline</div>
  <a href="/my-parcel/code">Code</a><a href="tel:+254700000000">Call</a>
  <form method="post"><button>Send</button></form>
  <div data-photos="10" data-most="3">
    <div data-when="large" hidden><p data-words="{name} is too large"></p></div>
    <div data-when="kind" hidden><p data-words="{name} is no photo"></p></div>
    <div data-when="many" hidden></div>
    <input type="file" accept="image/jpeg,image/png" multiple>
  </div>
  <div data-position="100" hidden>
    <input type="hidden"><input type="hidden">
    <div data-when="busy" hidden></div><div data-when="found" hidden></div>
    <div data-when="refused" hidden></div>
    <div data-when="wide" hidden><p data-metres="about {metres} metres"></p></div>
    <button type="button">Here</button>
  </div>
  <p data-busy="Loading…"></p>`;

const one = <Kind extends HTMLElement = HTMLElement>(selector: string) =>
  document.querySelector<Kind>(selector) as Kind;
const shown = () =>
  [...document.querySelectorAll<HTMLElement>("[data-when]")]
    .filter(({ hidden }) => !hidden)
    .map((note) => note.dataset.when);

let isOnline = true;
const position = vi.fn<Geolocation["getCurrentPosition"]>();

beforeEach(() => {
  isOnline = true;
  vi.spyOn(navigator, "onLine", "get").mockImplementation(() => isOnline);
  Object.defineProperty(navigator, "geolocation", {
    configurable: true,
    value: { getCurrentPosition: position },
  });
  Object.defineProperty(window, "isSecureContext", { configurable: true, value: true });
  // The page is new each time, so what the last one listened to must not answer for it.
  const fresh = document.createElement("body");
  fresh.innerHTML = page;
  document.documentElement.replaceChild(fresh, document.body);
  vi.spyOn(document, "addEventListener").mockImplementation((type: string, listener: unknown) => {
    fresh.addEventListener(type, listener as EventListener);
  });
  enhance();
});
afterEach(() => vi.restoreAllMocks());

const submit = () => fireEvent.submit(one("form"));

test("without a network nothing is sent, nothing is left, and the page says why", () => {
  isOnline = false;
  expect(submit()).toBe(false);
  expect(one("[data-offline]").hidden).toBe(false);
  expect(document.activeElement).toBe(one("[data-offline]"));
  expect(fireEvent.click(one("a[href^='/']"))).toBe(false);
  expect(fireEvent.click(one("a[href^='tel']"))).toBe(true);
});

test("a sending that was stopped lets the person send again, under the same key", () => {
  vi.useFakeTimers();
  expect(submit()).toBe(true);
  vi.advanceTimersByTime(19_000);
  expect(submit()).toBe(false);
  expect(one("[data-busy]").textContent).toBe("Loading…");
  vi.advanceTimersByTime(1_000);
  expect(one("[data-busy]").textContent).toBe("");
  expect(submit()).toBe(true);
  vi.useRealTimers();
});

test("a second press does not send twice", () => {
  expect(submit()).toBe(true);
  expect(submit()).toBe(false);
});

test("a photo that cannot be sent is named and taken out before it costs data", () => {
  const input = one<HTMLInputElement>("input[type=file]");
  const choose = (...files: File[]) => {
    Object.defineProperty(input, "files", { configurable: true, value: files });
    fireEvent.change(input);
  };
  choose(new File(["x".repeat(11)], "bag.jpg", { type: "image/jpeg" }));
  expect(shown()).toEqual(["large"]);
  expect(one("[data-when=large] p").textContent).toBe("bag.jpg is too large");
  choose(new File(["x"], "bag.pdf", { type: "application/pdf" }));
  expect(shown()).toEqual(["kind"]);
  choose(new File(["x"], "bag.jpg", { type: "image/jpeg" }));
  expect(shown()).toEqual([]);
});

test("a position is used only when it is exact", () => {
  const here = (accuracy: number) =>
    position.mockImplementationOnce((found) =>
      found({
        coords: { latitude: 0.5142799, longitude: 35.2697802, accuracy },
      } as GeolocationPosition),
    );
  const typed = () =>
    [...document.querySelectorAll<HTMLInputElement>("[data-position] input")].map(
      ({ value }) => value,
    );
  const press = () => fireEvent.click(one("[data-position] button"));
  expect(one("[data-position]").hidden).toBe(false);
  here(20);
  press();
  expect([shown(), typed()]).toEqual([["found"], ["0.51428", "35.26978"]]);
  here(400);
  press();
  expect([shown(), typed()]).toEqual([["wide"], ["", ""]]);
  expect(one("[data-when=wide] p").textContent).toBe("about 400 metres");
  position.mockImplementationOnce((_, refused) => refused?.({} as GeolocationPositionError));
  press();
  expect(shown()).toEqual(["refused"]);
});
