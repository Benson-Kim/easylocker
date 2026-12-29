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
  await desk.visits.arrive(parcelId, { arrivedAtMs, position, distanceM }, key, (id) =>
    desk.doorOf(id),
  );
  await desk.refresh();
}

/** A number that hides both sides, or null when the server gives none for this job. */
export async function numberToCall({ desk }: Pick<AppValue, "desk">, parcelId: string) {
  const job = desk.jobOf(parcelId);
  if (job === null) return null;
  const answer = await desk.server.calls.numberFor(job.id).catch(() => null);
  return answer?.state === "OK" ? answer.value : null;
}

/** Opens the dialler, and keeps that it was opened. Whether anyone answered, no app can see. */
export async function callOnRecord(app: Needs, parcelId: string, number: string) {
  const { desk, phone, clock } = app;
  await desk.visits.called(parcelId, { atMs: clock.nowMs(), result: "DIALLER" });
  await desk.refresh();
  await phone.open.dialler(number);
}
