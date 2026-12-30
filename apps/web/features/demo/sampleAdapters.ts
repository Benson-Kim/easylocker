import type { ParcelListPort, ParcelPage } from "../parcels/port";
import type { PaymentStatusPort } from "../payment/port";
import { never, refusal } from "./outcomes";
import { DEMO_NOW, samplePages, samplePayment } from "./sampleData";

export type ListOutcome = "fresh" | "lastSync" | "stale" | "empty" | "loading" | "failed";

/** A stale list becomes fresh on the first refresh, as the real one would. */
export function sampleParcelList(outcome: ListOutcome): ParcelListPort {
  let refreshed = false;
  const answer = (): Promise<ParcelPage> => {
    if (outcome === "loading") return never;
    if (outcome === "failed") return Promise.reject(refusal(503, "unavailable"));
    if (outcome !== "stale") return Promise.resolve(samplePages[outcome]);
    const page = refreshed ? samplePages.fresh : samplePages.stale;
    return Promise.resolve(page);
  };
  return {
    load: (_filters, _cursor, signal) => {
      const page = answer();
      page.then(
        () => {
          if (!signal.aborted) refreshed = true;
        },
        () => undefined,
      );
      return page;
    },
  };
}

export const samplePaymentStatus: PaymentStatusPort = {
  check: () => Promise.resolve({ ...samplePayment, asOf: DEMO_NOW }),
};
