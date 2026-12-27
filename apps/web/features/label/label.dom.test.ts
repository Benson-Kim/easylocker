// @vitest-environment happy-dom
import { cleanup, screen } from "@testing-library/react";
import { createElement } from "react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { createTranslator } from "../../lib/i18n/translate";
import { button, lost, press, refused, setScreen, showPage } from "../../lib/testing/page";
import { Label } from "./Label";
import { drawLabel } from "./drawLabel";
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
  recipient: { name: "Achieng Odhiambo", phone: "+254712000419" },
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

test("a label gives away neither the phone number nor the four digits typed with a code", () => {
  const words = labelWords(parcel(), createTranslator("en"));
  expect(words.scanned).toBe("4821709355128");
  expect(words.phone).toBe("Phone ends in 419");
  expect(JSON.stringify(words)).not.toMatch(/0419|712000/);
});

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

test("two people with one first name and the same last digits are told apart by the mark", () => {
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
  [refused(500, "internal"), "We could not load this label"],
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
        recipient: { name, phone: "+254712000419" },
        destination: { kind: "DOOR", words: where },
      }),
    );
    open();
    const label = await screen.findByRole("article");
    expect(label.getAttribute("data-crowding")).toBe(crowding);
  },
);
