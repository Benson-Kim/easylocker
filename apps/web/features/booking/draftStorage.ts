import type { Clock } from "../../lib/clock/ClockProvider";
import type { Draft, DraftOwner, DraftStore, Unfinished } from "./drafts";
import { draftEndsAt, keptForm, UNFINISHED_LIFE_MS } from "./keeping";
import { asPicked, emptyForm, STEPS } from "./model";

const DRAFTS = "booking-drafts:1:";
const UNFINISHED = "booking-unfinished:1:";
type DeviceStorage = Pick<Storage, "getItem" | "setItem" | "removeItem" | "key" | "length">;

const keyIn =
  (prefix: string) =>
  ({ personId, organisationId }: DraftOwner) =>
    `${prefix}${personId}:${organisationId}`;
const keyOf = keyIn(DRAFTS);
const unfinishedKeyOf = keyIn(UNFINISHED);

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

/** A draft kept by an older version of this page has no answer yet to what was added since. */
function withNewFields(value: unknown): unknown {
  if (!isRecord(value) || !isRecord(value.form)) return value;
  const form = { ...emptyForm, ...value.form };
  // Older pages wrote what was picked into the fields, as if someone had measured it.
  const isOlder = !("sizePreset" in value.form);
  return { ...value, form: isOlder ? { ...form, ...asPicked(form) } : form };
}

function isDraft(value: unknown): value is Draft {
  if (!isRecord(value) || !isRecord(value.form)) return false;
  const { form } = value;
  return (
    [value.id, value.key].every((part) => typeof part === "string") &&
    typeof value.savedAt === "number" &&
    Object.entries(emptyForm).every(
      ([name, sample]) => sample === null || typeof form[name] === typeof sample,
    ) &&
    (value.attempt === null || (isRecord(value.attempt) && isRecord(value.attempt.request)))
  );
}

interface Reading {
  text: string | null;
  drafts: readonly Draft[];
  /** The moment the first of them is past its time, and the list has to be made again. */
  until: number;
}

/** Anything unreadable is left out, so a damaged entry never stops the page. */
function parse(text: string | null): Draft[] {
  try {
    const stored: unknown = JSON.parse(text ?? "[]");
    return Array.isArray(stored) ? stored.map(withNewFields).filter(isDraft).map(kept) : [];
  } catch {
    return [];
  }
}

function parseUnfinished(text: string | null): Unfinished | null {
  try {
    const stored: unknown = JSON.parse(text ?? "null");
    if (!isRecord(stored)) return null;
    const draft = withNewFields(stored.draft);
    const step = STEPS.find((one) => one === stored.step);
    const { changedAt } = stored;
    return isDraft(draft) && step && typeof changedAt === "number"
      ? { draft: kept(draft), step, changedAt }
      : null;
  } catch {
    return null;
  }
}

const kept = (draft: Draft): Draft => ({ ...draft, form: keptForm(draft.form) });

/** Always the same list, because a page that is shown a new one each time never settles. */
const nothing: readonly Draft[] = [];

export function deviceDrafts(
  storage: () => DeviceStorage,
  target: EventTarget,
  clock: Clock,
): DraftStore {
  const listeners = new Set<() => void>();
  const announce = () => listeners.forEach((listener) => listener());
  /** What the browser refused to keep. */
  const memory = new Map<string, string>();
  const cache = new Map<string, Reading>();

  const textOf = (key: string): string | null => memory.get(key) ?? storage().getItem(key);
  const read = (key: string): readonly Draft[] => {
    let text: string | null;
    try {
      text = textOf(key);
    } catch {
      return nothing;
    }
    const known = cache.get(key);
    const now = clock();
    if (known && known.text === text && now < known.until) return known.drafts;
    const drafts = parse(text).filter((draft) => (draftEndsAt(draft) ?? Infinity) > now);
    const until = Math.min(...drafts.map((draft) => draftEndsAt(draft) ?? Infinity), Infinity);
    cache.set(key, { text, drafts, until });
    return drafts;
  };
  /** `text` is null when there is nothing left to keep. */
  const put = (key: string, text: string | null): boolean => {
    memory.delete(key);
    try {
      if (text === null) storage().removeItem(key);
      else storage().setItem(key, text);
      return true;
    } catch {
      memory.set(key, text ?? "");
      return false;
    }
  };
  const write = (key: string, drafts: readonly Draft[]): boolean => {
    const isKept = put(key, drafts.length === 0 ? null : JSON.stringify(drafts.map(kept)));
    announce();
    return isKept;
  };
  const readUnfinishedAt = (key: string): Unfinished | null => {
    const held = memory.get(key);
    let found: Unfinished | null;
    try {
      found = parseUnfinished(held ?? storage().getItem(key));
    } catch {
      return null;
    }
    if (!found) return null;
    const { id } = found.draft;
    const drafts = read(key.replace(UNFINISHED, DRAFTS));
    // The question whether it was booked is still open, however old it is.
    if (drafts.some((draft) => draft.id === id && draft.attempt !== null)) return found;
    const age = clock() - found.changedAt;
    if (age >= UNFINISHED_LIFE_MS) return null;
    if (age >= 0) return found;
    // The clock was wrong when it was written or is wrong now, so its day starts again.
    const restarted = { ...found, changedAt: clock() };
    put(key, JSON.stringify(restarted));
    return restarted;
  };
  const readUnfinished = (owner: DraftOwner) => readUnfinishedAt(unfinishedKeyOf(owner));
  const dropUnfinished = (owner: DraftOwner, draftId: string) => {
    if (readUnfinished(owner)?.draft.id === draftId) put(unfinishedKeyOf(owner), null);
  };
  const keysIn = (prefix: string): string[] => {
    const known = new Set(memory.keys());
    try {
      const device = storage();
      for (let index = 0; index < device.length; index += 1) known.add(device.key(index) ?? "");
    } catch {
      // The browser keeps nothing, so memory is all there is.
    }
    return [...known].filter((key) => key.startsWith(prefix));
  };
  const keysOf = (prefix: string, personId: string) => keysIn(`${prefix}${personId}:`);

  return {
    list: (owner) => read(keyOf(owner)),
    countElsewhere: (owner) =>
      keysOf(DRAFTS, owner.personId)
        .filter((key) => key !== keyOf(owner))
        .reduce((total, key) => total + read(key).length, 0),
    isReadable: () => {
      try {
        storage().getItem(DRAFTS);
        return true;
      } catch {
        return false;
      }
    },
    save: (owner, draft) => {
      const others = read(keyOf(owner)).filter(({ id }) => id !== draft.id);
      return write(keyOf(owner), [...others, draft]);
    },
    remove: (owner, draftId) => {
      write(
        keyOf(owner),
        read(keyOf(owner)).filter(({ id }) => id !== draftId),
      );
      dropUnfinished(owner, draftId);
    },
    removeAllOf: (personId) => {
      keysOf(UNFINISHED, personId).forEach((key) => put(key, null));
      keysOf(DRAFTS, personId).forEach((key) => write(key, []));
    },
    unfinished: readUnfinished,
    keepUnfinished: (owner, unfinished) =>
      put(unfinishedKeyOf(owner), JSON.stringify({ ...unfinished, draft: kept(unfinished.draft) })),
    dropUnfinished,
    holdings: (personId) => {
      const drafts = keysOf(DRAFTS, personId).flatMap(read);
      const sent = drafts.filter(({ attempt }) => attempt !== null);
      const unfinished = keysOf(UNFINISHED, personId)
        .map((key) => readUnfinishedAt(key)?.draft.id)
        .filter((id) => id !== undefined && !sent.some((draft) => draft.id === id));
      return { drafts: drafts.length, unanswered: sent.length, unfinished: unfinished.length };
    },
    tidy: () => {
      for (const key of keysIn(UNFINISHED)) if (!readUnfinishedAt(key)) put(key, null);
      for (const key of keysIn(DRAFTS)) {
        const drafts = read(key);
        if (drafts.length < parse(textOf(key)).length) write(key, drafts);
      }
    },
    arrive: (personId) => {
      const own = `${UNFINISHED}${personId}:`;
      keysIn(UNFINISHED)
        .filter((key) => !key.startsWith(own))
        .forEach((key) => put(key, null));
    },
    subscribe: (onChange) => {
      listeners.add(onChange);
      target.addEventListener("storage", onChange);
      return () => {
        listeners.delete(onChange);
        target.removeEventListener("storage", onChange);
      };
    },
  };
}
