// @vitest-environment happy-dom
import { cleanup, screen } from "@testing-library/react";
import { createElement } from "react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import type { ApiClient } from "../../lib/api/client";
import { createTranslator } from "../../lib/i18n/translate";
import { button, lost, press, refused, setScreen, showPage } from "../../lib/testing/page";
import { Label } from "./Label";
import { drawLabel } from "./drawLabel";
import { labelAdapter } from "./adapter";
import { calledBy, labelWords } from "./model";
import type { LabelParcel, LabelPort } from "./port";
import { sharePicture } from "./sharePicture";

vi.mock("next/navigation", () => ({
  useServerInsertedHTML: () => undefined,
  useRouter: () => ({ push: vi.fn() }),
}));

const parcel = (more: Partial<LabelParcel> = {}): LabelParcel => ({
  asOf: Date.now(),
  trackingNumber: "4821709355128",
  recipientName: "Achieng Odhiambo",
  destination: { kind: "LOCKER", words: "Kisumu Mega Plaza, Kisumu" },
  size: { lengthMm: 300, widthMm: 200, heightMm: 150, weightG: 2_500 },
  isWithSeller: true,
  ...more,
});
const load = vi.fn<LabelPort["load"]>();
const open = (online = true) =>
  showPage(createElement(Label, { port: { load }, parcelId: "p1", online }));

beforeEach(() => {
  load.mockReset().mockResolvedValue(parcel());
  setScreen("phone");
});
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

/** The end of a phone number opens a parcel together with the number that is printed here. */
const DIGITS_OF_THE_PHONE = /\d*(?:19|0004|7120)\d*/;
const answered = (name: string, landmark: string | null = null) =>
  labelAdapter({
    parcel: async () => ({
      as_of: new Date().toISOString(),
      tracking_number: "4821709355128",
      recipient: { name, phone: "+254712000419", email: null },
      destination: {
        kind: "DOOR",
        name: null,
        location: null,
        address: { area: "Eldoret", text: "House 14", landmark },
      },
      size: { length_mm: 300, width_mm: 200, height_mm: 150, weight_g: 2_500 },
      status: "BOOKED",
    }),
  } as unknown as ApiClient);

test.each([
  ["Achieng Odhiambo", null],
  ["Achieng Odhiambo", "Blue gate, call 0712 000 419"],
  ["Achieng 0712000419", "near the church +254-712-000-419"],
  ["0712.000.419 Achieng", "(0712) 000419"],
  ["0712000419", "Blue gate"],
  ["+254712000419", null],
])(
  "no label of %s, %s carries a digit of the phone, on paper or as a picture",
  async (name, where) => {
    const written: string[] = [];
    vi.spyOn(HTMLCanvasElement.prototype, "getContext").mockReturnValue({
      scale: () => undefined,
      fillRect: () => undefined,
      drawImage: () => undefined,
      measureText: () => ({ width: 1 }),
      fillText: (text: string) => void written.push(text),
    } as never);
    const found = await answered(name, where).load("p1", new AbortController().signal);
    for (const language of ["en", "sw"] as const) {
      drawLabel(labelWords(found, createTranslator(language)), document.createElement("canvas"));
    }
    load.mockResolvedValue(found);
    open();
    const label = await screen.findByRole("article");
    for (const paper of [/Small label, A6/, /Full page, A4/]) {
      await press(screen.getByRole("radio", { name: paper }));
      expect(label.outerHTML).not.toMatch(DIGITS_OF_THE_PHONE);
    }
    expect(written.join(" ")).not.toMatch(DIGITS_OF_THE_PHONE);
    expect(written.join(" ")).toContain("House 14");
    expect(written.join(" ")).not.toContain(" ,");
    expect(written.join(" ")).toContain("55128");
    vi.restoreAllMocks();
  },
);

test.each([
  ["Achieng Odhiambo", "Achieng"],
  ["  Brian   Kiprop Mutai ", "Brian"],
  ["Mama Njeri Wambui", "Mama Njeri"],
  ["Dr. Achieng Odhiambo", "Dr. Achieng"],
  ["Mr Otieno", "Mr Otieno"],
  ["Abdi-Rahman Hassan", "Abdi-Rahman"],
  ["Mama", "Mama"],
  ["Halima", "Halima"],
])("on a label %s is called %s", (name, called) => {
  expect(calledBy(name)).toBe(called);
});

test("neither the page nor the picture that is shared holds the whole name or number", async () => {
  const written: string[] = [];
  vi.spyOn(HTMLCanvasElement.prototype, "getContext").mockReturnValue({
    scale: () => undefined,
    fillRect: () => undefined,
    drawImage: () => undefined,
    measureText: () => ({ width: 1 }),
    fillText: (text: string) => void written.push(text),
  } as never);
  const words = labelWords(parcel(), createTranslator("en"));
  drawLabel(words, document.createElement("canvas"));
  open();
  const label = await screen.findByRole("article");
  for (const text of [written.join(" "), label.textContent]) {
    expect(text).toContain("Achieng");
    expect(text).not.toMatch(/Odhiambo|0419|712000/);
    expect(text).toContain("55128");
    expect(text).toContain("Kisumu Mega Plaza");
  }
  vi.restoreAllMocks();
});

test("two people with one first name are told apart by the end of the parcel number", () => {
  const marks = ["4821709355128", "4821709364412"].map(
    (trackingNumber) => labelWords(parcel({ trackingNumber }), createTranslator("en")).mark,
  );
  expect(marks).toEqual(["55128", "64412"]);
});

test("shows what is printed, and prints it", async () => {
  const print = vi.fn();
  vi.stubGlobal("print", print);
  open();
  const label = await screen.findByRole("article", { name: /^Label of parcel/ });
  expect(label.textContent).toMatch(/4821.7093.55128/);
  expect(label.textContent).toContain("Kisumu Mega Plaza");
  expect(label.getAttribute("data-print")).toBe("a6");
  await press(screen.getByRole("radio", { name: /Full page, A4/ }));
  expect(label.getAttribute("data-print")).toBe("a4");
  await press(button("Print the label"));
  expect(print).toHaveBeenCalledTimes(1);
});

test("a picture that cannot be made says what to do instead", async () => {
  open();
  await press(await screen.findByRole("button", { name: "Share as an image" }));
  expect(await screen.findByText(/We could not make the image/)).toBeTruthy();
});

test("closing the share sheet is no failure and saves nothing", async () => {
  const picture = new Blob(["x"], { type: "image/png" });
  const click = vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => undefined);
  const share = vi.fn().mockRejectedValue(new DOMException("", "AbortError"));
  vi.stubGlobal("navigator", { canShare: () => true, share });
  expect(await sharePicture(picture, "label.png")).toBe("dismissed");
  expect(click).not.toHaveBeenCalled();
  vi.stubGlobal("navigator", {});
  expect(await sharePicture(picture, "label.png")).toBe("saved");
  expect(click).toHaveBeenCalledTimes(1);
  click.mockRestore();
});

test("a parcel that has left needs no label", async () => {
  load.mockResolvedValue(parcel({ isWithSeller: false }));
  open();
  expect(await screen.findByText("This parcel no longer needs a label")).toBeTruthy();
  expect(screen.queryByRole("button", { name: "Print the label" })).toBeNull();
});

test("says it is loading", () => {
  load.mockReturnValue(new Promise(() => undefined));
  open();
  expect(screen.getByRole("status").textContent).toContain("Loading the label");
});

test.each([
  [refused(404, "not_found"), "We could not find this parcel"],
  [refused(403, "missing_permission"), "You cannot see this"],
  [refused(500, "internal_error"), "We could not load this label"],
  [lost(), "We could not reach our system"],
])("%s is told apart from the others", async (error, title) => {
  load.mockRejectedValue(error);
  open();
  expect(await screen.findByText(title)).toBeTruthy();
});

test("without a network it can still be printed, and an old one says how old", async () => {
  open(false);
  expect(await screen.findByText(/You can still print or share this label/)).toBeTruthy();
  cleanup();
  load.mockResolvedValue(parcel({ asOf: Date.now() - 2 * 24 * 60 * 60_000 }));
  open();
  expect(await screen.findByText(/This is 2 days old/)).toBeTruthy();
});

test.each([
  ["Achieng", "Kapsoya, Blue gate", null],
  ["Achieng Odhiambo", "Eldoret CBD, Shop 4, Zion Mall, Uganda Road", "long"],
  ["Achieng Odhiambo", "past the church, ".repeat(40), "longest"],
])(
  "an address for %s that needs more room is printed smaller, not on a second label",
  async (name, where, crowding) => {
    load.mockResolvedValue(
      parcel({
        recipientName: name,
        destination: { kind: "DOOR", words: where },
      }),
    );
    open();
    const label = await screen.findByRole("article");
    expect(label.getAttribute("data-crowding")).toBe(crowding);
  },
);
