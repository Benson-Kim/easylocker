import { newId } from "../offline/crypto";
import type { LeftBehind } from "../offline/leftBehind";
import type { Clock, RandomSource, Signer } from "../offline/ports";
import { SIGNATURE_HEADER, signRequest } from "../offline/wire/deviceRequest";
import { hasAtLeast, isText, isWhole } from "../offline/wire/shape";
import { type ApiClient, bytesOf } from "./apiClient";

export type HandInAnswer =
  | "NOTHING_LEFT"
  | "NO_NETWORK"
  /** This server cannot take them yet. They stay on the phone. */
  | "NOT_AVAILABLE"
  | "REFUSED";

const PART = 50;
const MOST_ROUNDS = 100;

interface HandedIn {
  readonly batch_id: string;
  readonly left_by: string;
  readonly acknowledged_through: number;
}

const isHandedIn = hasAtLeast({
  batch_id: isText,
  left_by: isText,
  acknowledged_through: isWhole(0),
});

/** Asks once per part and never tries again by itself. The next time the phone sends, it asks. */
export async function handInLeft(options: {
  readonly api: ApiClient;
  readonly deviceId: string;
  readonly signer: Signer;
  readonly left: LeftBehind;
  readonly clock: Clock;
  readonly random: RandomSource;
}): Promise<HandInAnswer> {
  const { api, deviceId, signer, left, clock, random } = options;
  for (let round = 0; round < MOST_ROUNDS; round += 1) {
    const part = await left.next(PART);
    if (part === null) return "NOTHING_LEFT";
    if (part.events.length === 0) return "REFUSED";
    const batchId = newId(random);
    const body = bytesOf({
      batch_id: batchId,
      device_id: deviceId,
      left_by: part.leftBy,
      sent_at_ms: clock.nowMs(),
      events: part.events,
    });
    const answer = await api.send({
      method: "POST",
      path: "/device-events/left-behind",
      body,
      headers: { [SIGNATURE_HEADER]: await signRequest("left-behind", body, signer) },
      isAnonymous: true,
    });
    if (answer.state === "NO_ANSWER") return "NO_NETWORK";
    if (answer.state === "PROBLEM") {
      const { status } = answer.problem;
      return status === 404 || status === 405 ? "NOT_AVAILABLE" : "REFUSED";
    }
    if (!isHandedIn(answer.body)) return "NO_NETWORK";
    const said = answer.body as HandedIn;
    if (said.batch_id !== batchId || said.left_by !== part.leftBy) return "NO_NETWORK";
    if (!(await left.accepted(part, said.acknowledged_through))) return "REFUSED";
  }
  return "NO_NETWORK";
}
