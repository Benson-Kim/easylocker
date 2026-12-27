// @vitest-environment happy-dom
import { fireEvent, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { enhance } from "./enhance";
import { shrink } from "./shrink";

const LARGEST = 100;
const page = `
  <form method="post" enctype="multipart/form-data">
    <div data-photos="${LARGEST}" data-most="3">
      <div data-when="large" hidden><p data-words="{name} is too large"></p></div>
      <div data-when="kind" hidden><p data-words="{name} is no photo"></p></div>
      <div data-when="many" hidden></div>
      <div data-when="busy" hidden></div>
      <div data-when="ready" hidden></div>
      <div data-when="asItWas" hidden></div>
      <input type="file" accept="image/jpeg,image/png" multiple>
    </div>
    <button>Send</button>
  </form>`;

let chosen: File[];
let drawn: { width: number; height: number }[];
let isNoisy: boolean;
let canDraw: boolean;
let open: (picture: { onload: () => void; onerror: () => void }) => void;

const input = () => document.querySelector("input") as HTMLInputElement;
const form = () => document.querySelector("form") as HTMLFormElement;
const shown = () =>
  [...document.querySelectorAll<HTMLElement>("[data-when]")]
    .filter(({ hidden }) => !hidden)
    .map((note) => note.dataset.when);
const photo = (size: number, name = "bag.png", type = "image/png") =>
  new File(["x".repeat(size)], name, { type });
const choose = (...files: File[]) => {
  chosen = files;
  fireEvent.change(input());
};

beforeEach(() => {
  drawn = [];
  isNoisy = false;
  canDraw = true;
  open = (picture) => picture.onload();
  const fresh = document.createElement("body");
  fresh.innerHTML = page;
  document.documentElement.replaceChild(fresh, document.body);
  Object.defineProperty(input(), "files", {
    configurable: true,
    get: () => chosen,
    set: (next: File[]) => {
      chosen = [...next];
    },
  });
  Object.defineProperty(input(), "value", {
    configurable: true,
    set: () => {
      chosen = [];
    },
  });
  // What an earlier page listened to must not answer for this one.
  vi.spyOn(document, "addEventListener").mockImplementation((type: string, listener: unknown) => {
    fresh.addEventListener(type, listener as EventListener);
  });
  vi.stubGlobal(
    "DataTransfer",
    class {
      files: File[] = [];
      items = { add: (file: File) => void this.files.push(file) };
    },
  );
  vi.stubGlobal(
    "Image",
    class {
      naturalWidth = 4_000;
      naturalHeight = 3_000;
      onload = () => undefined;
      onerror = () => undefined;
      set src(_: string) {
        open(this);
      }
    },
  );
  vi.spyOn(HTMLCanvasElement.prototype, "getContext").mockImplementation((() =>
    canDraw
      ? {
          fillRect: () => undefined,
          drawImage: (_: unknown, _x: number, _y: number, width: number, height: number) =>
            void drawn.push({ width, height }),
          getImageData: () => ({ data: new Uint8ClampedArray(16).fill(isNoisy ? 90 : 255) }),
        }
      : null) as unknown as HTMLCanvasElement["getContext"]);
  vi.spyOn(HTMLCanvasElement.prototype, "toBlob").mockImplementation((done) =>
    done(new Blob(["small"], { type: "image/jpeg" })),
  );
  shrink();
  enhance();
});
afterEach(() => {
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

test("a photo that is too large to send is made smaller, and drawn again without what it carried", async () => {
  choose(photo(LARGEST + 1), photo(5, "label.jpeg", "image/jpeg"));
  expect(shown()).toEqual(["busy"]);
  await waitFor(() => expect(shown()).toEqual(["ready"]));
  expect(chosen.map(({ name, type, size }) => [name, type, size])).toEqual([
    ["bag.jpg", "image/jpeg", 5],
    ["label.jpg", "image/jpeg", 5],
  ]);
  expect(drawn).toEqual([
    { width: 1_600, height: 1_200 },
    { width: 1_600, height: 1_200 },
  ]);
});

test("nothing is sent while a photo is being made ready", async () => {
  choose(photo(5));
  expect(fireEvent.submit(form())).toBe(false);
  await waitFor(() => expect(shown()).toEqual(["ready"]));
  expect(fireEvent.submit(form())).toBe(true);
});

test.each([
  ["the browser cannot draw", () => void (canDraw = false)],
  ["the browser gives back noise in place of a drawing", () => void (isNoisy = true)],
  ["the photo cannot be opened", () => void (open = (picture) => picture.onerror())],
])("when %s, a small photo goes as it is and the page says so", async (_, spoil) => {
  spoil();
  const file = photo(5);
  choose(file);
  await waitFor(() => expect(shown()).toEqual(["asItWas"]));
  expect(chosen).toEqual([file]);
  expect(fireEvent.submit(form())).toBe(true);
});

test("a photo that is still too large is refused by its name, as before", async () => {
  canDraw = false;
  choose(photo(LARGEST + 1));
  await waitFor(() => expect(shown()).toEqual(["large"]));
  expect(document.querySelector("[data-when=large] p")?.textContent).toBe("bag.png is too large");
});

test("what is no photo is refused at once", () => {
  choose(photo(5, "bag.pdf", "application/pdf"));
  expect(shown()).toEqual(["kind"]);
});

test("the photos that were chosen last are the ones that count", async () => {
  const waiting: (() => void)[] = [];
  open = (picture) => void waiting.push(() => picture.onload());
  choose(photo(5, "first.png"));
  await waitFor(() => expect(waiting).toHaveLength(1));
  choose(photo(5, "second.png"));
  await waitFor(() => expect(waiting).toHaveLength(2));
  waiting.forEach((go) => go());
  await waitFor(() => expect(shown()).toEqual(["ready"]));
  expect(chosen.map(({ name }) => name)).toEqual(["second.jpg"]);
});
