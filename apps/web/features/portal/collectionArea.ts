import type { DraftOwner } from "../booking/drafts";
import type { CollectionArea } from "../booking/useBooking";

const PREFIX = "collection-area:1:";

/** A convenience only, so a browser that keeps nothing just asks again. */
export function deviceCollectionArea(owner: DraftOwner): CollectionArea {
  const key = `${PREFIX}${owner.personId}:${owner.organisationId}`;
  return {
    read: () => {
      try {
        return window.localStorage.getItem(key) ?? "";
      } catch {
        return "";
      }
    },
    write: (area) => {
      try {
        window.localStorage.setItem(key, area);
      } catch {
        // Asked for again next time.
      }
    },
  };
}

/** Removes what this device remembers, for everyone or for everyone but one person. */
export function forgetCollectionAreas(exceptPersonId?: string): void {
  const own = exceptPersonId ? `${PREFIX}${exceptPersonId}:` : null;
  try {
    const { localStorage } = window;
    Object.keys(localStorage)
      .filter((key) => key.startsWith(PREFIX) && (own === null || !key.startsWith(own)))
      .forEach((key) => localStorage.removeItem(key));
  } catch {
    // Nothing was kept.
  }
}
