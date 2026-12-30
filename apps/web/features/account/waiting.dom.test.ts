// @vitest-environment happy-dom
import type { ProblemCode } from "../../lib/api/problem";
import { act, cleanup, screen } from "@testing-library/react";
import { createElement } from "react";
import { afterEach, expect, test, vi } from "vitest";

import "../../lib/i18n/admin";
import {
  button,
  field,
  lost,
  press,
  refused,
  setScreen,
  showPage,
  type,
} from "../../lib/testing/page";
import { Invitations } from "../session/Invitations";
import type { SessionPort } from "../session/port";
import DetailsForm from "./DetailsForm";
import Devices from "./Devices";

vi.mock("next/navigation", () => ({
  useServerInsertedHTML: () => undefined,
  useRouter: () => ({ push: vi.fn() }),
}));
afterEach(cleanup);

test("own details are held still after a lost answer, and asked about again as they were", async () => {
  setScreen("phone");
  const save = vi.fn().mockRejectedValueOnce(lost()).mockResolvedValue({});
  const account = { version: 3, name: "Grace Njeri", phone: "+254700000401", email: null };
  showPage(
    createElement(DetailsForm, {
      port: { save, inClash: () => null },
      account,
      online: true,
    }),
  );
  type("Name", "Grace N. Kamau");
  await press(button("Save"));
  expect(await screen.findByText("We do not know if this was saved")).toBeTruthy();
  expect(field("Name").disabled).toBe(true);
  await press(button("Check again"));
  expect(save.mock.calls[1]).toEqual(save.mock.calls[0]);
});

test("one device is signed out at a time, and the others say so", async () => {
  let end: (value: unknown) => void = () => undefined;
  const signOut = vi.fn(() => new Promise((resolve) => (end = resolve)));
  const device = (id: string) => ({
    id,
    name: `Phone ${id}`,
    place: null,
    isThisOne: false,
    lastUsedAt: Date.now(),
  });
  showPage(
    createElement(Devices, {
      port: { list: async () => [device("a"), device("b")], signOut },
      online: true,
    }),
  );
  await press(await screen.findByRole("button", { name: "Sign out: Phone a" }));
  expect(button("Sign out: Phone b")).toHaveProperty("disabled", true);
  await act(async () => end({}));
  expect(button("Sign out: Phone b")).toHaveProperty("disabled", false);
});

test("after a lost answer the button of an invitation checks again, and only that one works", async () => {
  const answerInvitation = vi
    .fn<SessionPort["answerInvitation"]>()
    .mockRejectedValueOnce(lost())
    .mockResolvedValue({} as never);
  const invitation = { organisationId: "o", role: "seller_staff" };
  showPage(
    createElement(Invitations, {
      port: { answerInvitation },
      invitations: [
        { ...invitation, id: "1", organisationName: "Umoja" },
        { ...invitation, id: "2", organisationName: "Baraka" },
      ],
      online: true,
      onAnswered: () => undefined,
    }),
  );
  await press(button("Say no to Umoja"));
  await screen.findByText("We do not know if this was saved");
  const live = screen.getAllByRole<HTMLButtonElement>("button").filter(({ disabled }) => !disabled);
  expect(live.map((one) => one.textContent)).toEqual(["Check again"]);
  await press(button("Check again"));
  expect(answerInvitation.mock.calls[1]).toEqual(answerInvitation.mock.calls[0]);
  expect(await screen.findByText("You said no to Umoja")).toBeTruthy();
});

test.each<[number, ProblemCode, string]>([
  [403, "staff_stay_outside", "You cannot join this organisation"],
  [409, "leave_other_organisations_first", "Leave your other organisations first"],
])("%i %s says why the invitation cannot be accepted", async (status, code, title) => {
  showPage(
    createElement(Invitations, {
      port: { answerInvitation: vi.fn().mockRejectedValue(refused(status, code)) },
      invitations: [{ id: "1", organisationId: "o", organisationName: "Umoja", role: "support" }],
      online: true,
      onAnswered: () => undefined,
    }),
  );
  await press(button("Accept the invitation from Umoja"));
  expect(await screen.findByText(title)).toBeTruthy();
  expect(button("Accept the invitation from Umoja")).toHaveProperty("disabled", false);
});
