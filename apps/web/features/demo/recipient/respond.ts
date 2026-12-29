import { type Contact, sampleContact } from "../../recipient/contact";
import { addressOf, stepIn } from "../../recipient/address";
import { drawPage, respond, visitLanguage } from "../../recipient/respond";
import type { Form } from "../../recipient/page";
import { answer, type Posted, type Site } from "../../recipient/serve";
import type { PageId, Step, View } from "../../recipient/view";
import { wordsIn } from "../../recipient/words";
import { NOW } from "./data";
import { loadingPage } from "./Loading";
import { samplePort } from "./samplePort";
import { type Sample, samples } from "./samples";
import { RECIPIENT_DEMO_PATH, recipientState } from "./states";

const isSame = (one: Step = {}, other: Step = {}) =>
  one.step === other.step && one.shop === other.shop && one.about === other.about;

const sampleAt = (page: PageId, state: string): Sample => samples[page][state] ?? {};

function hrefFor(page: PageId, state: string, step: Step = {}): string {
  const query = new URLSearchParams({ state, ...step });
  return `${addressOf(RECIPIENT_DEMO_PATH, page)}?${query}`;
}

/** The tracking page that belongs with each of the other pages. */
const homes: Partial<Record<PageId, string>> = {
  refuse: "booked",
  door: "address",
  rider: "rider",
  missed: "missed",
  place: "question",
  report: "delivered",
  myReport: "disputed",
};

/** Leads to the state that a sample names, that shows this step, or that comes first. */
export const demoHref =
  (from: PageId, { leads }: Sample = {}) =>
  (page: PageId, step: Step = {}): string => {
    const hasStep = Object.keys(step).length > 0;
    const named = page === "parcel" ? (leads?.parcel ?? homes[from] ?? "atShop") : leads?.[page];
    if (named && !hasStep) return hrefFor(page, named);
    const states = Object.entries(samples[page]);
    const shows = states.find(
      ([, sample]) => !sample.typed && !sample.isLoading && isSame(sample.step, step),
    );
    if (shows) return hrefFor(page, shows[0]);
    const kindOnly = states.find(([, sample]) => step.about && sample.step?.about);
    return hrefFor(page, (kindOnly ?? states[0] ?? [""])[0], step);
  };

function typedInto({ typed = {}, photo }: Sample): Posted {
  const texts = (name: string) => (typed[name] === undefined ? [] : [typed[name]]);
  const form: Form = {
    text: (name) => typed[name] ?? "",
    all: texts,
    files: () => (photo ? [photo()] : []),
  };
  const values = Object.fromEntries(
    Object.entries(typed)
      .filter(([name]) => name !== "do")
      .map(([name, value]) => [name, [value]]),
  );
  return { action: typed.do ?? "", key: "sample", form, values };
}

/** One state of one page, drawn by the same code as the real page. */
export async function respondWithSample(
  request: Request,
  page: PageId,
  contact: Contact = sampleContact,
): Promise<Response> {
  const url = new URL(request.url);
  const state = recipientState(page, url.searchParams.get("state"));
  const sample = sampleAt(page, state);
  const { port, ledTo } = samplePort(sample);
  const href = demoHref(page, sample);
  const site: Site = {
    port,
    contact,
    now: sample.now ?? NOW,
    href,
    newKey: () => "sample",
    onward: (to, step) => {
      const next = ledTo();
      return next === null ? href(to, step) : hrefFor(to, recipientState(to, next));
    },
    isOffline: sample.isOffline ?? false,
    ...(sample.position ? { position: sample.position } : {}),
  };
  const words = wordsIn(visitLanguage(request), contact);
  const isShown = request.method === "GET" && !url.searchParams.has("language");

  if (isShown && sample.isLoading) {
    const view: View = { ...plainView(site), words };
    return drawPage(
      page,
      { kind: "page", status: 200, shown: loadingPage(page, view), view, offline: [] },
      request,
    );
  }
  if (isShown) {
    const posted = sample.typed ? typedInto(sample) : null;
    const isSent = posted !== null && posted.action !== "";
    const drawn = await answer(isSent || !posted ? site : { ...site, typed: posted.values }, {
      page,
      step: { ...sample.step, ...stepIn(url.searchParams) },
      words,
      posted: isSent ? posted : null,
    });
    if (drawn.kind === "page") return drawPage(page, { ...drawn, status: 200 }, request);
  }
  for (const [name, value] of Object.entries(sample.step ?? {})) {
    if (!url.searchParams.has(name)) url.searchParams.set(name, value);
  }
  return respond(new Request(url, request), page, site);
}

const plainView = ({ now, href }: Site): Omit<View, "words"> => ({
  now,
  href,
  step: {},
  attempt: null,
  isOffline: false,
  key: "",
});
