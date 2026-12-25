import type { Draft, DraftOwner, DraftStore, Unfinished } from "./drafts";
import { emptyForm, STEPS } from "./model";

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
  return isRecord(value) && isRecord(value.form)
    ? { ...value, form: { ...emptyForm, ...value.form } }
    : value;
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

/** Anything unreadable is left out, so a damaged entry never stops the page. */
function parse(text: string | null): Draft[] {
  try {
    const stored: unknown = JSON.parse(text ?? "[]");
    return Array.isArray(stored) ? stored.map(withNewFields).filter(isDraft) : [];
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
      ? { draft, step, changedAt }
      : null;
  } catch {
    return null;
  }
}

/** Always the same list, because a page that is shown a new one each time never settles. */
const nothing: readonly Draft[] = [];

export function deviceDrafts(storage: () => DeviceStorage, target: EventTarget): DraftStore {
  const listeners = new Set<() => void>();
  const announce = () => listeners.forEach((listener) => listener());
  /** What the browser refused to keep. */
  const memory = new Map<string, string>();
  const cache = new Map<string, { text: string | null; drafts: readonly Draft[] }>();

  const read = (key: string): readonly Draft[] => {
    let text = memory.get(key) ?? null;
    try {
      text ??= storage().getItem(key);
    } catch {
      return nothing;
    }
    const known = cache.get(key);
    if (known && known.text === text) return known.drafts;
    const drafts = parse(text);
    cache.set(key, { text, drafts });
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
    const isKept = put(key, drafts.length === 0 ? null : JSON.stringify(drafts));
    announce();
    return isKept;
  };
  const readUnfinished = (owner: DraftOwner): Unfinished | null => {
    const key = unfinishedKeyOf(owner);
    const held = memory.get(key);
    if (held !== undefined) return parseUnfinished(held);
    try {
      return parseUnfinished(storage().getItem(key));
    } catch {
      return null;
    }
  };
  const dropUnfinished = (owner: DraftOwner, draftId: string) => {
    if (readUnfinished(owner)?.draft.id === draftId) put(unfinishedKeyOf(owner), null);
  };
  const keysOf = (prefix: string, personId: string): string[] => {
    const known = new Set(memory.keys());
    try {
      const device = storage();
      for (let index = 0; index < device.length; index += 1) known.add(device.key(index) ?? "");
    } catch {
      // The browser keeps nothing, so memory is all there is.
    }
    return [...known].filter((key) => key.startsWith(`${prefix}${personId}:`));
  };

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
    keepUnfinished: (owner, unfinished) => put(unfinishedKeyOf(owner), JSON.stringify(unfinished)),
    dropUnfinished,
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
