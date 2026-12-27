import { metresBetween } from "../work/visits";
import { type AppValue, positionNow } from "./useApp";

type Needs = Pick<AppValue, "desk" | "phone" | "clock">;

/** Writes the arrival. A phone that gives no position arrives as well. */
export async function arrive({ desk, phone, clock }: Needs, parcelId: string, key: string) {
  const arrivedAtMs = clock.nowMs();
  const position = await positionNow(phone);
  const pin = desk.jobOf(parcelId)?.place.pin ?? null;
  const distanceM =
    position === null || pin === null ? null : metresBetween(position, pin.position);
  await desk.visits.arrive(parcelId, { arrivedAtMs, position, distanceM }, key);
  await desk.refresh();
}

/**
 * Opens the dialler with a number that hides both sides, or with support's, who then call the
 * number on the parcel. The rider is never shown whose number it is.
 */
export async function callFor(app: Needs & Pick<AppValue, "supportNumber">, parcelId: string) {
  const { desk, phone, clock, supportNumber } = app;
  const job = desk.jobOf(parcelId);
  const answer = job === null ? null : await desk.server.calls.numberFor(job.id);
  const number = answer?.state === "OK" ? answer.value : supportNumber;
  if (number === null) return;
  await desk.visits.called(parcelId, { atMs: clock.nowMs(), result: "DIALLER" });
  await desk.refresh();
  await phone.open.dialler(number);
}
