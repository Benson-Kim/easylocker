import type { PageId } from "../../lib/navigation/entries";
import { isPageId } from "../../lib/navigation/menu";
import { PERSON_IDS, type PersonId } from "./sampleData";
import { SCENARIO_IDS, type ScenarioId, scenarios } from "./scenarios";

export const PREVIEW_PATH = "/demo/preview";

/** Where inside the preview the person has gone. `null` is the page the scenario opens on. */
export type DemoPlace = PageId | "booking" | "signedOut" | null;

export interface DemoSelection {
  scenario: ScenarioId;
  person: PersonId;
  organisation: string | null;
  place: DemoPlace;
}

export type QueryValues = Record<string, string | string[] | undefined>;

function oneOf<Value extends string>(options: readonly Value[], value: unknown): Value | null {
  return options.find((option) => option === value) ?? null;
}

function parsePlace(value: unknown): DemoPlace {
  return isPageId(value) ? value : oneOf(["booking", "signedOut"], value);
}

/** Query values come from the address bar, so anything unexpected falls back to a default. */
export function parseSelection(query: QueryValues): DemoSelection {
  return {
    scenario: oneOf(SCENARIO_IDS, query.state) ?? "ready",
    person: oneOf(PERSON_IDS, query.person) ?? "seller",
    organisation: typeof query.organisation === "string" ? query.organisation : null,
    place: parsePlace(query.place),
  };
}

export function previewHref(selection: DemoSelection): string {
  const query = new URLSearchParams({ state: selection.scenario, person: selection.person });
  if (selection.organisation) query.set("organisation", selection.organisation);
  if (selection.place) query.set("place", selection.place);
  return `${PREVIEW_PATH}?${query}`;
}

/** Turns an address inside the app into one inside the preview. */
export function resolveInPreview(selection: DemoSelection, path: string): string {
  const [, first = "", ...rest] = path.split("/");
  const place = rest.length > 0 || !isPageId(first) ? "booking" : first;
  const { sync } = scenarios[selection.scenario];
  const scenario = sync === "settled" ? "ready" : selection.scenario;
  return previewHref({ ...selection, scenario, place });
}
