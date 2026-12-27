import type { PageId } from "../../lib/navigation/entries";
import { isOurStaff, isPageId } from "../../lib/navigation/menu";
import { currentOrganisation } from "../shell/model";
import { PERSON_IDS, type PersonId, sampleSession } from "./sampleData";
import { DEMO_SCREEN_IDS, type DemoScreenId, demoScreens, screenAt, screenState } from "./screens";
import type { DemoScreen } from "./screens/types";
import { SCENARIO_IDS, type ScenarioId, scenarios } from "./scenarios";

export const PREVIEW_PATH = "/demo/preview";

/** Where inside the preview the person has gone. `null` is the page the scenario opens on. */
export type DemoPlace = PageId | "booking" | "signedOut" | null;

export interface DemoSelection {
  /** One of the designed screens. Null shows the shell with its own scenarios. */
  screen: { id: DemoScreenId; state: string } | null;
  scenario: ScenarioId;
  person: PersonId;
  organisation: string | null;
  place: DemoPlace;
}

export type QueryValues = Record<string, string | string[] | undefined>;

function oneOf<Value extends string>(options: readonly Value[], value: unknown): Value | null {
  return options.find((option) => option === value) ?? null;
}

const personOf = (screen: DemoScreenId): PersonId | null => {
  const { person }: DemoScreen = demoScreens[screen];
  return person ?? null;
};

function parsePlace(value: unknown): DemoPlace {
  return isPageId(value) ? value : oneOf(["booking", "signedOut"], value);
}

/** Query values come from the address bar, so anything unexpected falls back to a default. */
export function parseSelection(query: QueryValues): DemoSelection {
  const screen = oneOf(DEMO_SCREEN_IDS, query.screen);
  return {
    screen: screen && { id: screen, state: screenState(screen, query.state) },
    scenario: (screen ? null : oneOf(SCENARIO_IDS, query.state)) ?? "ready",
    person: oneOf(PERSON_IDS, query.person) ?? (screen && personOf(screen)) ?? "seller",
    organisation: typeof query.organisation === "string" ? query.organisation : null,
    place: parsePlace(query.place),
  };
}

export function previewHref(selection: DemoSelection): string {
  const { screen, scenario, person } = selection;
  const query = new URLSearchParams({ state: screen?.state ?? scenario, person });
  if (screen) query.set("screen", screen.id);
  if (selection.organisation) query.set("organisation", selection.organisation);
  if (selection.place) query.set("place", selection.place);
  return `${PREVIEW_PATH}?${query}`;
}

const isSeller = ({ person, organisation }: DemoSelection) =>
  currentOrganisation(sampleSession(person, organisation)).permissions.includes("parcels.book");

/** Turns an address inside the app into one inside the preview. */
export function resolveInPreview(selection: DemoSelection, path: string): string {
  const { permissions } = currentOrganisation(
    sampleSession(selection.person, selection.organisation),
  );
  const target = screenAt(path, isOurStaff(permissions));
  if (target && (!target.isSellersOnly || isSeller(selection))) {
    const { id } = target;
    const wasOffline = selection.screen?.state === "offline" && "offline" in demoScreens[id].states;
    const state = screenState(id, wasOffline ? "offline" : (target.state ?? "ready"));
    return previewHref({ ...selection, screen: { id, state }, place: null });
  }
  const [, first = "", ...rest] = path.split("/");
  const place = rest.length > 0 || !isPageId(first) ? "booking" : first;
  const { sync } = scenarios[selection.scenario];
  const scenario = sync === "settled" ? "ready" : selection.scenario;
  return previewHref({ ...selection, screen: null, scenario, place });
}
