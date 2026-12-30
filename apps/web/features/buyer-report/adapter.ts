import type { ApiClient } from "../../lib/api/client";
import type { BuyerReportPort, Problem } from "./port";

const PROBLEMS: Readonly<Record<Problem, true>> = {
  not_received: true,
  wrong_or_empty: true,
  damaged: true,
  not_ordered: true,
  cannot_collect: true,
  other: true,
  seller_says_no: true,
  seller_is_silent: true,
  wrong_till: true,
  asked_for_more: true,
};
const known = (word: string | null): Problem | null =>
  word !== null && Object.hasOwn(PROBLEMS, word) ? (word as Problem) : null;

export function buyerReportAdapter(api: ApiClient): BuyerReportPort {
  return {
    load: async (parcelId, signal) => {
      const { case: found } = await api.buyersReport(parcelId, signal);
      return (
        found && {
          number: found.reference,
          problem: known(found.trouble ?? found.kind),
          at: Date.parse(found.created_at),
          isClosed: found.closed_at !== null,
          maySee: found.seller_may_see,
          entries: found.entries.map(({ kind, created_at, body, photos }) => ({
            kind,
            at: Date.parse(created_at),
            words: body,
            photos: photos.map(({ id, gone_at }) => ({ id, isGone: gone_at !== null })),
          })),
        }
      );
    },
    photo: async (parcelId, photoId) => {
      const { media_type, content } = await api.buyersPhoto(parcelId, photoId);
      return `data:${media_type};base64,${content}`;
    },
  };
}
