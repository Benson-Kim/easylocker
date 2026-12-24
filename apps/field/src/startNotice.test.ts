import { expect, test } from "vitest";

import { startNotice } from "./startNotice";
import { TestPhone } from "./offline/testing/phone";

const previous = { deviceId: "device-1", keyId: "ab".repeat(16), alg: "ed25519" } as const;

test("a locked store says what happened, that the work is still there and whom to ask", () => {
  const { title, lines } = startNotice({ state: "STORE_LOCKED", reason: "KEY_MISSING", previous });
  expect(title).toBe("Contact support");
  expect(lines.join(" ")).toMatch(/stopped recording.*still on this phone.*Do not uninstall/);
  expect(lines).toContain("Device: device-1");
});

test.each([
  [null, "The stored hand-overs are gone from this phone. Contact support."],
  [0, "No hand-over is waiting to be sent."],
  [1, "1 hand-over is not sent yet. Send first, then pair again."],
  [4, "4 hand-overs are not sent yet. Send first, then pair again."],
])("a lost key with %s unsent hand-overs", (unsentEvents, line) => {
  const pairing = new TestPhone().parts;
  const start = { state: "PAIR_AGAIN", previous, unsentEvents, outbox: null, pairing } as const;
  expect(startNotice(start).lines).toContain(line);
});
