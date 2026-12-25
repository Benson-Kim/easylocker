import { formatMoney } from "../../lib/format/values";
import type { MessageKey, Translator } from "../../lib/i18n/translate";
import { TILL_PATH } from "../../lib/navigation/entries";
import { parcelViewHref, type ParcelView } from "../../lib/navigation/parcelViews";
import type { HomeCounts, HomeSummary } from "./port";

type Words = Pick<Translator, "t" | "plural">;

export interface Seller {
  /** Such as `pending`, `active` or `suspended`. */
  status: string;
  canBook: boolean;
  /** Registration and the till belong to an administrator. */
  isAdministrator: boolean;
  /** Where registration can be followed. Null while there is no such page. */
  registrationHref: string | null;
}

export type Group = ParcelView;

export interface CountTile {
  group: Group;
  /** Null while nobody has counted. */
  value: number | null;
  label: string;
  href: string;
  needsAttention: boolean;
}

const groups: readonly { group: Group; count: keyof HomeCounts; label: MessageKey }[] = [
  { group: "attention", count: "needsAttention", label: "home.attention" },
  { group: "transit", count: "inTransit", label: "home.transit" },
  { group: "waiting", count: "waiting", label: "home.waiting" },
  { group: "delivered", count: "deliveredThisWeek", label: "home.deliveredThisWeek" },
];

function tiles({ counts }: HomeSummary, { t }: Words): CountTile[] {
  return groups.map(({ group, count, label }) => {
    const value = counts?.[count] ?? null;
    return {
      group,
      value,
      // The list cannot be asked for one week of deliveries, so without a count it says less.
      label: t(value === null && group === "delivered" ? "home.delivered" : label),
      href: parcelViewHref(group),
      needsAttention: group === "attention" && value !== null && value > 0,
    };
  });
}

export type TaskState = "done" | "waiting" | "toDo" | "notYet" | "needsYou";

export interface Task {
  id: "registration" | "till" | "firstParcel";
  title: string;
  state: TaskState;
  body: string;
  /** Where to do it. Null when there is nothing to do, or nowhere yet. */
  href: string | null;
}

const registrationStates: Readonly<Record<string, TaskState>> = {
  active: "done",
  pending: "waiting",
};

function registration(
  summary: HomeSummary,
  { status, registrationHref }: Seller,
  { t }: Words,
): Task {
  const known = Object.hasOwn(registrationStates, status) ? registrationStates[status] : undefined;
  const state = summary.refusedDocument ? "needsYou" : (known ?? "needsYou");
  const body = summary.refusedDocument
    ? t("home.task.registration.refused", { reason: summary.refusedDocument })
    : t(
        state === "done"
          ? "home.task.registration.done"
          : state === "waiting"
            ? "home.task.registration.waiting"
            : "home.task.registration.stopped",
      );
  return {
    id: "registration",
    title: t("home.task.registration"),
    state,
    body,
    href: state === "done" ? null : registrationHref,
  };
}

function till({ number }: { number: string | null }, { t }: Words): Task {
  return {
    id: "till",
    title: t("home.task.till"),
    state: "done",
    body: number === null ? t("home.task.till.isSet") : t("home.task.till.done", { number }),
    href: null,
  };
}

/** What a new seller still has to do. The till is left out while nobody can say if there is one. */
export function firstTasks(summary: HomeSummary, seller: Seller, words: Words): Task[] {
  const { t } = words;
  const isActive = seller.status === "active";
  const tasks = [registration(summary, seller, words)];
  if (summary.till) tasks.push(till(summary.till, words));
  if (summary.till === null) {
    tasks.push({
      id: "till",
      title: t("home.task.till"),
      state: "toDo",
      body: t("home.task.till.toDo"),
      href: TILL_PATH,
    });
  }
  tasks.push({
    id: "firstParcel",
    title: t("home.task.firstParcel"),
    state: isActive ? "toDo" : "notYet",
    body: t(isActive ? "home.task.firstParcel.toDo" : "home.task.firstParcel.notYet"),
    href: isActive && seller.canBook ? "/book" : null,
  });
  if (seller.isAdministrator) return tasks;
  return tasks.map((task) =>
    task.id === "firstParcel" || task.state === "done"
      ? task
      : { ...task, body: t("home.task.administrator"), href: null },
  );
}

/** Null when nobody waits, or when it is not this person's to answer. */
function claimWords(claims: HomeSummary["claims"], { t, plural }: Words): string | null {
  if (claims === undefined || claims?.count === 0) return null;
  if (claims === null) return t("home.claims.unknown");
  const { count, amount, isMore } = claims;
  return isMore
    ? t("home.claims.many", { count })
    : plural("home.claims", count, { amount: formatMoney(amount) });
}

export interface HomeScreen {
  /** A new seller sees what to do first. Everyone else sees what is going on. */
  kind: "first" | "daily" | "quiet";
  tiles: CountTile[];
  tasks: Task[];
  progress: string;
  feeBalance: string | null;
  claims: string | null;
  canBook: boolean;
}

export function homeScreen(summary: HomeSummary, seller: Seller, words: Words): HomeScreen {
  const { counts, claims, feeBalance, hasParcels } = summary;
  const tasks = firstTasks(summary, seller, words);
  const done = tasks.filter(({ state }) => state === "done").length;
  const isQuiet = counts !== null && Object.values(counts).every((count) => count === 0);
  return {
    kind: !hasParcels ? "first" : isQuiet ? "quiet" : "daily",
    tiles: tiles(summary, words),
    tasks,
    progress: words.t("home.first.progress", { done, total: tasks.length }),
    feeBalance: feeBalance && formatMoney(feeBalance),
    claims: claimWords(claims, words),
    canBook: seller.canBook && seller.status === "active",
  };
}
