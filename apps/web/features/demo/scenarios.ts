import type { MessageKey } from "../../lib/i18n/translate";
import type { PageId } from "../../lib/navigation/entries";
import type { ShellDialog } from "../shell/model";
import type { ListOutcome } from "./sampleAdapters";
import type { sampleSync, sampleUnsent } from "./sampleData";

export type DemoContent = "parcels" | "noPermission" | "bookingConflict" | "payment" | "crash";

export interface Scenario {
  label: MessageKey;
  menuPage: PageId;
  content: DemoContent;
  list: ListOutcome;
  sync: keyof typeof sampleSync;
  unsent: keyof typeof sampleUnsent;
  dialog: ShellDialog | null;
}

const ready: Omit<Scenario, "label"> = {
  menuPage: "parcels",
  content: "parcels",
  list: "fresh",
  sync: "settled",
  unsent: "none",
  dialog: null,
};
const offline = { ...ready, list: "lastSync", sync: "offline", unsent: "both" } as const;

export const scenarios = {
  ready: { ...ready, label: "demo.scenario.ready" },
  loading: { ...ready, label: "demo.scenario.loading", list: "loading" },
  empty: { ...ready, label: "demo.scenario.empty", list: "empty" },
  error: { ...ready, label: "demo.scenario.error", list: "failed" },
  noPermission: {
    ...ready,
    label: "demo.scenario.noPermission",
    menuPage: "money",
    content: "noPermission",
  },
  offline: { ...offline, label: "demo.scenario.offline" },
  stale: { ...ready, label: "demo.scenario.stale", list: "stale" },
  editedElsewhere: {
    ...ready,
    label: "demo.scenario.editedElsewhere",
    content: "bookingConflict",
  },
  unknown: { ...ready, label: "demo.scenario.unknown", menuPage: "money", content: "payment" },
  signOut: { ...offline, label: "demo.scenario.signOut", dialog: "signOut" },
  organisations: { ...ready, label: "demo.scenario.organisations", dialog: "organisations" },
  more: { ...ready, label: "demo.scenario.more", dialog: "more" },
  offlineEmpty: {
    ...ready,
    label: "demo.scenario.offlineEmpty",
    list: "lastSync",
    sync: "offlineEmpty",
  },
  sending: { ...ready, label: "demo.scenario.sending", sync: "sending", unsent: "oneSending" },
  sent: { ...ready, label: "demo.scenario.sent", sync: "sent" },
  refused: { ...ready, label: "demo.scenario.refused", sync: "refused", unsent: "oneRefused" },
  noReply: { ...ready, label: "demo.scenario.noReply", sync: "noReply", unsent: "oneNoReply" },
  crash: { ...ready, label: "demo.scenario.crash", content: "crash" },
} as const satisfies Record<string, Scenario>;

export type ScenarioId = keyof typeof scenarios;
export const SCENARIO_IDS = Object.keys(scenarios) as ScenarioId[];
