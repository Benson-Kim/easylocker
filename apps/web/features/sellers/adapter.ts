import type { ApiClient } from "../../lib/api/client";
import { type StaffApi, staffApi } from "../../lib/api/staffApi";
import { moneyFromApi } from "../../lib/format/amount";
import type { Seller, SellersPort } from "./port";

const PAGE_SIZE = 25;
const CURRENCY = "KES";

type SellerDto = Awaited<ReturnType<StaffApi["sellers"]>>["items"][number];

const sellerOf = (item: SellerDto): Seller => ({
  id: item.id,
  version: item.version,
  name: item.name,
  shortName: item.code,
  isBusiness: item.legal_type === "business",
  status: item.status,
  registeredAt: Date.parse(item.created_at),
});

export function sellersAdapter(
  api: ApiClient,
  { seesLimits }: { seesLimits: boolean },
): SellersPort {
  const staff = staffApi(api);
  return {
    list: async (status, cursor, signal) => {
      const page = await staff.sellers({ status, limit: PAGE_SIZE, cursor }, signal);
      return {
        asOf: Date.parse(page.as_of),
        sellers: page.items.map(sellerOf),
        nextCursor: page.next_cursor,
      };
    },
    load: async (sellerId, signal) => {
      const [seller, limits] = await Promise.all([
        staff.seller(sellerId, signal),
        seesLimits
          ? staff.sellerLimits(sellerId, signal).catch(() => {
              signal.throwIfAborted();
              return null;
            })
          : null,
      ]);
      return {
        ...sellerOf(seller),
        asOf: Date.parse(seller.as_of),
        country: seller.country,
        phone: seller.phone,
        email: seller.email,
        address: seller.address,
        taxNumber: seller.tax_id_masked,
        isTaxNumberChecked: seller.kyc_level > 0,
        papers: seller.documents.map((paper) => ({
          id: paper.id,
          version: paper.version,
          kind: paper.kind,
          isPicture: paper.mime.startsWith("image/"),
          sizeKb: Math.max(1, Math.round(paper.size_bytes / 1024)),
          answer: paper.review_status,
          answeredBy: paper.reviewed_by,
          endsOn: paper.expires_on,
          sentAt: Date.parse(paper.created_at),
        })),
        decisions: seller.decisions.map((one) => ({
          decision: one.decision,
          reason: one.reason,
          by: one.decided_by,
          at: Date.parse(one.created_at),
        })),
        limits: limits && {
          parcelsPerDay: limits.parcels_per_day,
          mostValue: moneyFromApi(limits.max_declared_value, CURRENCY),
        },
      };
    },
    decide: ({ sellerId, version, decision, reason }, key) =>
      staff.decideSeller(decision, sellerId, { version, reason }, key),
    answerPaper: ({ sellerId, paperId, version, isGood }, key) =>
      staff.answerPaper(isGood ? "accept" : "reject", sellerId, paperId, { version }, key),
  };
}
