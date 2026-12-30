// @vitest-environment happy-dom
import type { Answers } from "@easylocker/contracts";
import { cleanup, screen } from "@testing-library/react";
import { createElement } from "react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import type { ApiClient } from "../../lib/api/client";
import { button, lost, press, setScreen, showPage } from "../../lib/testing/page";
import { buyerReportAdapter } from "./adapter";
import { BuyerReport } from "./BuyerReport";

type Case = NonNullable<Answers["GET /parcels/{parcelId}/case"]["case"]>;
type Photo = Answers["GET /parcels/{parcelId}/case/photos/{photoId}"];

const wrote: Case["entries"] = [
  {
    kind: "opened",
    is_ours: false,
    body: '<img src=x onerror="alert(1)"> https://evil.example',
    author_name: null,
    created_at: "2026-12-29T17:40:00Z",
    photos: [
      { id: "photo-1", width: 1200, height: 900, gone_at: null },
      { id: "photo-2", width: 1200, height: 900, gone_at: "2027-03-29T17:40:00Z" },
    ],
  },
  {
    kind: "objected",
    is_ours: false,
    body: "",
    author_name: null,
    created_at: "2026-12-30T17:40:00Z",
    photos: [],
  },
];
const report: Case = {
  reference: "E7K4MQ29",
  kind: "wrong_or_empty",
  trouble: null,
  status: "open",
  created_at: "2026-12-29T17:40:00Z",
  closed_at: null,
  seller_may_see: false,
  entries: [],
};
const photo = vi.fn<(parcelId: string, photoId: string) => Promise<Photo>>();

const open = (found: Partial<Case> | null | Error) => {
  const buyersReport = async () => {
    if (found instanceof Error) throw found;
    return { as_of: "2026-12-29T18:00:00Z", case: found && { ...report, ...found } };
  };
  const port = buyerReportAdapter({ buyersReport, buyersPhoto: photo } as unknown as ApiClient);
  return showPage(createElement(BuyerReport, { port, parcelId: "p1" }), "en");
};

beforeEach(() => {
  photo.mockReset().mockResolvedValue({
    as_of: "2026-12-29T18:00:00Z",
    media_type: "image/jpeg",
    content: "/9j/",
  });
  setScreen("phone");
});
afterEach(cleanup);

test("nothing is said when nothing was reported", async () => {
  open(null);
  await vi.waitFor(() => expect(document.querySelector("section")).toBeNull());
});

test("without the buyer's yes the seller reads the kind and the limit, and no words", async () => {
  open({});
  expect(await screen.findByText("It is wrong or empty")).toBeTruthy();
  expect(screen.getByText(/only you can give it back/)).toBeTruthy();
  expect(screen.getByText(/has not allowed us to show you/)).toBeTruthy();
  expect(screen.queryByRole("list")).toBeNull();
});

test("with it, words are text, and a photo is fetched only when somebody presses", async () => {
  open({ seller_may_see: true, entries: wrote });
  expect(await screen.findByText(/onerror="alert\(1\)"/)).toBeTruthy();
  expect(document.querySelector("img, main a")).toBeNull();
  expect(screen.getByText("They do not agree with our answer.")).toBeTruthy();
  expect(screen.getByText("This photo was deleted.")).toBeTruthy();
  expect(photo).not.toHaveBeenCalled();
  await press(button("Show photo 1"));
  const shown = await screen.findByAltText<HTMLImageElement>("Photo 1 from the buyer");
  expect(shown.src).toBe("data:image/jpeg;base64,/9j/");
  expect(photo.mock.calls).toEqual([["p1", "photo-1"]]);
});

test("a photo that does not come can be asked for again", async () => {
  photo.mockRejectedValueOnce(lost());
  open({ seller_may_see: true, entries: wrote });
  await press(await screen.findByRole("button", { name: "Show photo 1" }));
  expect(await screen.findByText("We could not load it. Try again.")).toBeTruthy();
  await press(button("Show photo 1"));
  expect(await screen.findByAltText("Photo 1 from the buyer")).toBeTruthy();
});

test("a word it does not know is no guess, and a failure is not silence", async () => {
  open({ kind: "stolen" as Case["kind"] });
  expect(await screen.findByText("A problem that this page has no words for")).toBeTruthy();
  cleanup();
  open(lost());
  expect(await screen.findByText(/could not check whether/)).toBeTruthy();
});
