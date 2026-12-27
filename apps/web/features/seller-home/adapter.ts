import type { ApiClient } from "../../lib/api/client";
import { moneyFromApi } from "../../lib/format/amount";
import { DEFAULT_CURRENCY } from "../../lib/format/defaults";
import type { HomeSummary, SellerHomePort } from "./port";

const CLAIMS_READ = 25;

export interface HomeReader {
  answersPayments: boolean;
  /** Whether this person may see the whole till. */
  seesTill: boolean;
}

/** The server has no summary yet, so this puts one together from what it does send. */
export function sellerHomeAdapter(api: ApiClient, reader: HomeReader): SellerHomePort {
  const claims = async (signal: AbortSignal): Promise<HomeSummary["claims"]> => {
    const { items, next_cursor } = await api.payments(
      { status: ["CLAIMED_PAID"], limit: CLAIMS_READ },
      signal,
    );
    const amounts = items.map(({ amount, currency }) => moneyFromApi(amount, currency));
    return {
      count: items.length,
      isMore: next_cursor !== null,
      amount: {
        minor: amounts.reduce((sum, { minor }) => sum + minor, 0),
        currency: amounts[0]?.currency ?? DEFAULT_CURRENCY,
      },
    };
  };
  const till = async (signal: AbortSignal): Promise<HomeSummary["till"]> => {
    const { till: number } = await api.till(signal);
    return number === null ? null : { number: reader.seesTill ? number : null };
  };

  return {
    load: async (signal) => {
      const { as_of, items } = await api.parcels({ limit: 1 }, signal);
      const hasParcels = items.length > 0;
      // Home still opens when one of these fails. It then says less, and never "nothing waits".
      const [waiting, payee] = await Promise.all([
        hasParcels && reader.answersPayments ? claims(signal).catch(() => null) : undefined,
        hasParcels ? undefined : till(signal).catch(() => undefined),
      ]);
      return {
        asOf: Date.parse(as_of),
        hasParcels,
        counts: null,
        feeBalance: null,
        ...(waiting === undefined ? {} : { claims: waiting }),
        ...(payee === undefined ? {} : { till: payee }),
      };
    },
  };
}
