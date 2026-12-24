import { expect, test } from "vitest";

import { fromHex, signerFrom, softwareKey } from "./crypto";
import { beginPairing, completePairing } from "./pairing";
import { seedOf } from "./testing/fakes";
import { FakeHardwareKeys, withHighS } from "./testing/hardwareKeys";
import { REGISTRATION, TestPhone, transfer } from "./testing/phone";
import { casesOf } from "./testing/signedEventVectors";
import { isEventSignedBy, signEvent } from "./wire/deviceEvent";

const NOT_DER = new Uint8Array(70);

async function hardwarePhone() {
  const phone = new TestPhone();
  const hardware = new FakeHardwareKeys("TEE");
  phone.signingKeys = hardware;
  await beginPairing(phone.parts);
  await completePairing(phone.parts, REGISTRATION);
  return { phone, hardware, core: await phone.open() };
}

async function signatureOfSomethingElse(): Promise<Uint8Array> {
  return softwareKey("p256", seedOf(101)).sign(new Uint8Array(3));
}

test("a DER signature with a high s is stored as r and low s", async () => {
  const { phone, core } = await hardwarePhone();
  const event = await core.record(transfer("one"));
  expect(event).toMatchObject({ alg: "p256", signature: expect.stringMatching(/^[0-9a-f]{128}$/) });
  expect(await phone.provenEvents()).toEqual([event]);
});

test.each(casesOf("sign_event").filter(({ input }) => input.alg === "p256"))(
  "a key with high s fits the shared vector: $name",
  async ({ input, expected }) => {
    const key = softwareKey("p256", fromHex(input.private_key_hex));
    const sign = async (message: Uint8Array) => withHighS(await key.sign(message));
    const signer = signerFrom({ ...key, sign });
    const event = await signEvent(input.event, signer);
    expect(event).toEqual(expected.event);
    expect(isEventSignedBy(event, signer)).toBe(true);
  },
);

test("two bad signatures in a row are not stored and the third try is", async () => {
  const { phone, hardware, core } = await hardwarePhone();
  hardware.faults.push(await signatureOfSomethingElse(), NOT_DER);
  hardware.signatures = 0;
  const event = await core.record(transfer("one"));
  expect(hardware.signatures).toBe(3);
  expect(await phone.provenEvents()).toEqual([event]);
});

test("a chip that keeps signing wrongly stores nothing and is not asked for ever", async () => {
  const { phone, hardware, core } = await hardwarePhone();
  const bad = await signatureOfSomethingElse();
  hardware.faults.push(bad, bad, bad);
  hardware.signatures = 0;
  await expect(core.record(transfer("one"))).rejects.toMatchObject({ code: "SIGNING_FAILED" });
  expect(hardware.signatures).toBe(3);
  expect(await phone.provenEvents()).toEqual([]);
  expect((await core.record(transfer("one"))).sequence).toBe(1);
});

test("a key that cannot sign is found out before the server registers it", async () => {
  const phone = new TestPhone();
  const hardware = new FakeHardwareKeys("STRONGBOX");
  hardware.faults.push(NOT_DER, NOT_DER, NOT_DER);
  phone.signingKeys = hardware;
  await expect(beginPairing(phone.parts)).rejects.toMatchObject({ code: "SIGNING_FAILED" });
});
