import { excess } from "../../lib/format/limits";
import type { Language } from "../../lib/i18n/translate";
import type { Contact } from "./contact";
import { CHECK, CHECKED, failurePage, notSent } from "./failures";
import { type AnyPage, type Form, type Outcome, type Shown, wrong } from "./page";
import { pages } from "./pages";
import { lockedPage, prove } from "./pages/find";
import { checkPage, otherPhonePage } from "./pages/otherPhone";
import { phonePage, SEND_PROOF, sendProof, TYPE_PROOF, typeProof } from "./pages/proof";
import { photosIn } from "./photos";
import { RecipientFailure, type RecipientPort, type Standing } from "./port";
import {
  type Attempt,
  type PageId,
  PHOTOS_SENT,
  PRESSED,
  PRESSED_KEY,
  type Step,
  type View,
} from "./view";
import type { Run, Words } from "./words";

export interface Site {
  port: RecipientPort;
  now: number;
  href: View["href"];
  privacyHref?: string | null;
  contact?: Contact;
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

const STANDINGS: readonly Standing[] = ["nobody", "link", "reader", "owner", "holder"];
const isEnough = (has: Standing, needs: Standing) =>
  STANDINGS.indexOf(has) >= STANDINGS.indexOf(needs);

/** The boxes people write or paste into. What is too long comes back whole, to be shortened. */
const LONG_TEXTS = ["words", "near", "spot"];
export const LONGEST_TEXT = 1_000;

const PROOFS = ["show", "goOn", TYPE_PROOF, SEND_PROOF];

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
  if (has === "nobody") return null;
  return needs === "holder" ? phonePage(page.id) : checkPage(page.id);
}

const actNeeds = (page: AnyPage, action: string): Standing => {
  if (page.needs === "nobody") return "nobody";
  if (page.phoneActs && action in page.phoneActs) return "holder";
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
  if (reason.kind === "changed") {
    if (view.attempt) return go(page.id);
    return go(page.id === "parcel" ? "find" : "parcel");
  }
  return {
    kind: "page",
    status: 503,
    shown: failurePage(page, reason, view),
    view,
    offline: view.words.runs("other.offline"),
  };
}

/** The form as it was, once it is certain that nothing was sent. Only the photos are gone from it. */
async function formAgain(page: AnyPage, view: View, port: RecipientPort, reference: string | null) {
  const drawn = await show(page, view, port);
  if (drawn.kind !== "page") return drawn;
  const { shown } = drawn;
  return { ...drawn, shown: { ...shown, news: notSent(page, reference, view) } };
}

const without = (values: Attempt["values"], names: readonly string[]): Attempt["values"] =>
  Object.fromEntries(Object.entries(values).filter(([name]) => !names.includes(name)));

const photosSent = (form: Form) => Number(form.text(PHOTOS_SENT)) || 0;

/** What was pressed before the digits were asked for. Null when nothing was. */
function pressedIn({ form, values }: Posted): Posted | null {
  const action = form.text(PRESSED);
  if (action === "" || PROOFS.includes(action)) return null;
  return {
    action,
    key: form.text(PRESSED_KEY),
    form,
    values: without(values, [PRESSED, PRESSED_KEY, "digits", "code"]),
  };
}

function carried({ action, key, form, values }: Posted): Attempt {
  const photos = photosIn(form).length;
  const more = { [PRESSED]: [action], [PRESSED_KEY]: [key] };
  const count = photos > 0 ? { [PHOTOS_SENT]: [String(photos)] } : {};
  return { action, values: { ...values, ...more, ...count }, problem: null };
}

/**
 * A sending with photos cannot be repeated as it was, and without them it would be another report
 * under the same key. So the server is asked what became of it, and the form comes back only when
 * it was not taken and never will be.
 */
async function check(page: AnyPage, posted: Posted, view: View, port: RecipientPort) {
  const { form, key, values } = posted;
  const action = form.text(CHECKED);
  const leadsTo = page.leadsTo?.[action];
  if (!leadsTo) return go(page.id);
  const attempt = {
    action,
    values: without(values, [CHECKED, PHOTOS_SENT]),
    photos: photosSent(form),
    problem: null,
  };
  try {
    if ((await port.whatBecameOf(key)) === "done") return go(leadsTo.go, leadsTo.step);
    return await formAgain(page, { ...view, attempt }, port, null);
  } catch (reason) {
    if (!(reason instanceof RecipientFailure) || reason.kind === "notAvailable") throw reason;
    // Asking failed, so what became of the sending is as unknown as before.
    const stillUnknown = new RecipientFailure("noAnswer", reason.reference);
    return failed(page, stillUnknown, { ...view, attempt, key });
  }
}

async function act(page: AnyPage, posted: Posted, view: View, port: RecipientPort) {
  const { action, form, key } = posted;
  const asked = { port, form, key, view };
  if (action === SEND_PROOF) return sendProof(asked, page);
  if (action === TYPE_PROOF) return typeProof(asked, page.id);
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
    if (allowed !== page) {
      const attempt = isProof ? null : carried(posted);
      const wish = page.phoneActs?.[action];
      // One press is enough: the code is on its way when the page asks for it.
      if (wish && standing !== "link") {
        await port.askForProof({ wish, language: words.language }, newKey());
      }
      return await show(allowed, { ...asIs, attempt }, port);
    }
    if (action === CHECK) return await check(page, posted, asIs, port);
    const attempt: Attempt = {
      action,
      values,
      photos: photosIn(posted.form).length,
      problem: null,
    };
    try {
      const outcome = await act(page, posted, { ...asIs, attempt, key }, port);
      const pressed = isProof && "go" in outcome ? pressedIn(posted) : null;
      if (pressed && isEnough(await port.standing(), actNeeds(page, pressed.action))) {
        const photos = pressed.action === CHECK ? 0 : photosSent(posted.form);
        if (photos === 0) return await answer(site, { ...visit, posted: pressed });
        const values = without(pressed.values, [PHOTOS_SENT]);
        const again = { action: pressed.action, values, photos, problem: null };
        return await formAgain(page, { ...asIs, attempt: again }, port, null);
      }
      if ("go" in outcome) return go(outcome.go, outcome.step, outcome.language ?? null);
      const isOfPhone = action === TYPE_PROOF || action === SEND_PROOF;
      const shownOn = isProof ? gate(page, standing, isOfPhone ? "holder" : "owner") : page;
      const wrong = { ...attempt, problem: outcome.problem };
      return await show(shownOn ?? page, { ...asIs, attempt: wrong }, port);
    } catch (reason) {
      const isCertain = reason instanceof RecipientFailure && reason.kind === "failed";
      if (isCertain && attempt.photos) {
        try {
          return await formAgain(page, { ...asIs, attempt }, port, reason.reference);
        } catch {
          return failed(page, reason, { ...asIs, attempt, key });
        }
      }
      return failed(page, reason, { ...asIs, attempt, key });
    }
  } catch (reason) {
    return failed(page, reason, asIs);
  }
}
