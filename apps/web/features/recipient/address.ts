import { REPORT_KINDS } from "./port";
import { PAGE_IDS, type PageId, type Step } from "./view";

/** Nothing in an address says whose parcel it is, or which. */
const paths: Readonly<Record<PageId, string>> = {
  find: "",
  parcel: "parcel",
  collect: "collect",
  code: "code",
  refuse: "refuse",
  messages: "messages",
  realSms: "is-this-sms-real",
  door: "address",
  rider: "rider",
  missed: "not-delivered",
  place: "another-place",
  time: "more-time",
  someone: "someone-else",
  payment: "pay-the-seller",
  report: "report",
  myReport: "my-report",
};

export const RECIPIENT_PATH = "/my-parcel";

export const pageAt = (segments: readonly string[]): PageId | null =>
  segments.length > 1 ? null : (PAGE_IDS.find((id) => paths[id] === (segments[0] ?? "")) ?? null);

export function addressOf(base: string, page: PageId, query: Step = {}): string {
  const address = [base, paths[page]].filter(Boolean).join("/");
  const more = new URLSearchParams(Object.entries(query)).toString();
  return more ? `${address}?${more}` : address;
}

const STEP = /^[a-z-]{1,20}$/;
const SHOP = /^[A-Za-z0-9-]{1,64}$/;

/** Anything unexpected in an address is left out. */
export function stepIn(query: URLSearchParams): Step {
  const step = query.get("step") ?? "";
  const shop = query.get("shop") ?? "";
  const about = REPORT_KINDS.find((kind) => kind === query.get("about"));
  return {
    ...(STEP.test(step) ? { step } : {}),
    ...(SHOP.test(shop) ? { shop } : {}),
    ...(about ? { about } : {}),
  };
}
