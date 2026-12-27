import { excess } from "../../lib/format/limits";
import type { Language } from "../../lib/i18n/translate";
import { failurePage } from "./failures";
import { type AnyPage, type Form, type Outcome, type Shown, wrong } from "./page";
import { pages } from "./pages";
import { lockedPage, prove } from "./pages/find";
import { checkPage, otherPhonePage } from "./pages/otherPhone";
import { RecipientFailure, type RecipientPort, type Standing } from "./port";
import type { Attempt, PageId, Step, View } from "./view";
import type { Run, Words } from "./words";

export interface Site {
  port: RecipientPort;
  now: number;
  href: View["href"];
  privacyHref?: string | null;
  newKey: () => string;
  /** Where a press leads, when that is not simply where the page is. */
  onward?: View["href"];
  isOffline?: boolean;
  /** Text that is still in the fields because it could not be sent. */
  typed?: Attempt["values"];
  position?: NonNullable<View["position"]>;
}

export interface Posted {
  action: string;
  form: Form;
  values: Attempt["values"];
  key: string;
}

export interface Visit {
  page: PageId;
  step: Step;
  words: Words;
  posted: Posted | null;
}

export type Answer =
  | { kind: "page"; status: number; shown: Shown; view: View; offline: readonly Run[] }
  | { kind: "go"; page: PageId; step: Step; language: Language | null };

const STANDINGS: readonly Standing[] = ["nobody", "link", "reader", "owner"];
const isEnough = (has: Standing, needs: Standing) =>
  STANDINGS.indexOf(has) >= STANDINGS.indexOf(needs);

/** The boxes people write or paste into. What is too long comes back whole, to be shortened. */
const LONG_TEXTS = ["words", "near", "spot"];
export const LONGEST_TEXT = 1_000;

const PROOFS = ["show", "goOn"];

const needsOf = ({ needs }: AnyPage, step: Step) =>
  typeof needs === "function" ? needs(step) : needs;

const go = (page: PageId, step: Step = {}, language: Language | null = null): Answer => ({
  kind: "go",
  page,
  step,
  language,
});

/** What this browser may see instead, or the page itself. Null sends it to look for the parcel. */
function gate(page: AnyPage, has: Standing, needs: Standing): AnyPage | null {
  if (isEnough(has, needs)) return page;
  if (has === "link") return otherPhonePage;
  return has === "reader" ? checkPage(page.id) : null;
}

const actNeeds = (page: AnyPage, action: string): Standing => {
  if (page.needs === "nobody") return "nobody";
  return page.readerActs?.includes(action) ? "reader" : "owner";
};

async function show(page: AnyPage, view: View, port: RecipientPort): Promise<Answer> {
  const problem = view.attempt?.problem;
  const { words } = view;
  if (problem?.kind === "locked") {
    const shown = lockedPage(problem.until, view);
    return { kind: "page", status: 429, shown, view, offline: words.runs("other.offline") };
  }
  const data = await page.load(port);
  return {
    kind: "page",
    status: 200,
    shown: page.show(data, view),
    view,
    offline: page.offline(data, view),
  };
}

function failed(page: AnyPage, reason: unknown, view: View): Answer {
  if (!(reason instanceof RecipientFailure)) throw reason;
  if (reason.kind === "changed" && view.attempt) return go(page.id);
  return {
    kind: "page",
    status: 503,
    shown: failurePage(page, reason, view),
    view,
    offline: view.words.runs("other.offline"),
  };
}

async function act(page: AnyPage, posted: Posted, view: View, port: RecipientPort) {
  const { action, form, key } = posted;
  const asked = { port, form, key, view };
  if (PROOFS.includes(action)) return prove(asked, page.id);
  const { words } = view;
  for (const name of LONG_TEXTS) {
    const more = excess(form.text(name).replaceAll("\r\n", "\n"), LONGEST_TEXT);
    if (more > 0) return wrong(name, words.t("tooLong", { longest: LONGEST_TEXT, more }));
  }
  const run = page.acts?.[action];
  return run ? await run(asked) : ({ go: page.id } satisfies Outcome);
}

/** One visit to one page: who is asking, what they did, and what they see. */
export async function answer(site: Site, visit: Visit): Promise<Answer> {
  const { port, now, href, privacyHref = null, newKey, isOffline = false, position, typed } = site;
  const { step, words, posted } = visit;
  const page = pages[visit.page];
  const asIs: View = {
    words,
    now,
    href,
    privacyHref,
    step,
    attempt: typed ? { action: "", values: typed, problem: null } : null,
    isOffline,
    key: newKey(),
    ...(position ? { position } : {}),
  };
  try {
    const standing = await port.standing();
    const needs = needsOf(page, step);
    if (!posted) {
      const allowed = gate(page, standing, needs);
      return allowed ? await show(allowed, asIs, port) : go("find");
    }
    const { action, values, key } = posted;
    const isProof = PROOFS.includes(action);
    const allowed = gate(page, standing, isProof ? "link" : actNeeds(page, action));
    if (!allowed) return go("find");
    if (allowed !== page) return await show(allowed, asIs, port);
    const attempt: Attempt = { action, values, problem: null };
    try {
      const outcome = await act(page, posted, { ...asIs, attempt, key }, port);
      if ("go" in outcome) return go(outcome.go, outcome.step, outcome.language ?? null);
      const shownOn = isProof ? gate(page, standing, "owner") : page;
      const wrong = { ...attempt, problem: outcome.problem };
      return await show(shownOn ?? page, { ...asIs, attempt: wrong }, port);
    } catch (reason) {
      return failed(page, reason, { ...asIs, attempt, key });
    }
  } catch (reason) {
    return failed(page, reason, asIs);
  }
}
