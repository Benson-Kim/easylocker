// @vitest-environment happy-dom
import "../../lib/i18n/holders";

import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { createElement } from "react";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";

import { button, press, refused, setScreen } from "../../lib/testing/page";
import { staffElement, type StaffTesting } from "../../lib/testing/staff";
import { code, parcel, story } from "../demo/staff/story";
import type { ParcelStory, StaffParcelPort } from "./port";
import { StaffParcel } from "./StaffParcel";

vi.mock("next/navigation", () => ({
  useServerInsertedHTML: () => undefined,
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
}));

const port = {
  load: vi.fn<StaffParcelPort["load"]>(),
  sendAgain: vi.fn<StaffParcelPort["sendAgain"]>(),
  replace: vi.fn<StaffParcelPort["replace"]>(),
  sendBack: vi.fn<StaffParcelPort["sendBack"]>(),
  askSecond: vi.fn<StaffParcelPort["askSecond"]>(),
  contact: vi.fn<StaffParcelPort["contact"]>(),
  neverGotIt: vi.fn<StaffParcelPort["neverGotIt"]>(),
};
const expired: ParcelStory = {
  ...story,
  parcel: { ...parcel, status: "EXPIRED", canRequestReturn: true },
};

async function open(shown: ParcelStory, options: StaffTesting = {}) {
  port.load.mockResolvedValue(shown);
  const page = createElement(StaffParcel, { port, parcelId: "p", approvalId: null });
  render(staffElement(page, options));
  await screen.findByText("Its story, newest first");
}
const SEND = "Send it back to the seller";
const dialog = async () => within(await screen.findByRole("dialog"));

beforeEach(() => {
  setScreen("wide");
  vi.resetAllMocks();
});
afterEach(cleanup);

describe("sending a parcel back", () => {
  test("wants a reason, and is about the version that was seen", async () => {
    await open(expired);
    await press(button(SEND));
    const asked = await dialog();
    expect(asked.getByText(/call them first, because it does not turn round/)).toBeTruthy();
    await press(asked.getByRole("button", { name: "Send it back" }));
    expect(port.sendBack).not.toHaveBeenCalled();
    fireEvent.click(asked.getByLabelText("The place closes"));
    port.sendBack.mockResolvedValue(null);
    await press(asked.getByRole("button", { name: "Send it back" }));
    expect(port.sendBack.mock.calls[0]?.[0]).toEqual({
      ...{ parcelId: parcel.id, version: story.version, reason: "PLACE_CLOSES" },
    });
    expect(await screen.findByText(/Ask operations to give it to a rider/)).toBeTruthy();
  });

  test("says that money is owed when the recipient has paid", async () => {
    const paid = { ...expired.parcel, payOnDeliveryStatus: "CONFIRMED" } as const;
    await open({ ...expired, parcel: paid });
    await press(button(SEND));
    expect((await dialog()).getByText(/^The recipient has paid/)).toBeTruthy();
  });

  test("a seller who is still asked stops it, and the words say why", async () => {
    await open(expired);
    await press(button(SEND));
    const asked = await dialog();
    fireEvent.click(asked.getByLabelText("The place closes"));
    port.sendBack.mockRejectedValue(refused(409, "answer_awaited"));
    await press(asked.getByRole("button", { name: "Send it back" }));
    expect(await asked.findByText("The seller is still being asked")).toBeTruthy();
    expect(asked.queryByRole("button", { name: "Send it back" })).toBeNull();
  });

  test("says why it is not possible yet, or that it goes back already", async () => {
    await open(story);
    expect(screen.queryByRole("button", { name: SEND })).toBeNull();
    expect(screen.getByText(/^It waits for the recipient now/)).toBeTruthy();
    cleanup();
    await open({ ...story, parcel: { ...parcel, status: "AT_HUB" } });
    expect(screen.getByText(/^It cannot go back yet/)).toBeTruthy();
    cleanup();
    const items = [{ ...code, purpose: "return" } as const];
    await open({ ...story, codes: { items, hasMore: false } });
    expect(screen.getByText("It goes back to the seller already.")).toBeTruthy();
  });

  test("operations name a rider, and only support writes down who has it", async () => {
    await open(expired, { role: "operations" });
    expect(screen.getByRole("link", { name: "Give it to a rider" })).toBeTruthy();
    expect(screen.queryByRole("link", { name: "Someone else has it" })).toBeNull();
    cleanup();
    await open(expired);
    expect(screen.queryByRole("link", { name: "Give it to a rider" })).toBeNull();
    expect(screen.getByRole("link", { name: "Someone else has it" }).getAttribute("href")).toBe(
      `/parcels/${parcel.id}/correct`,
    );
  });
});
