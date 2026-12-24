import type { CollectionArea } from "../booking/useBooking";

const PREFIX = "collection-area:1:";

/** A convenience only, so a browser that keeps nothing just asks again. */
export function deviceCollectionArea(organisationId: string): CollectionArea {
  const key = `${PREFIX}${organisationId}`;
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

/** Removes what this device remembers for every organisation. */
export function forgetCollectionAreas(): void {
  try {
    const { localStorage } = window;
    Object.keys(localStorage)
      .filter((key) => key.startsWith(PREFIX))
      .forEach((key) => localStorage.removeItem(key));
  } catch {
    // Nothing was kept.
  }
}
