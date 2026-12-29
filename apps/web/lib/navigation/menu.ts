import { menuEntries, type PageId, pages } from "./entries";

export const TAB_COUNT = 3;

export interface Menu {
  /** Every page the person may open, in menu order. */
  all: PageId[];
  /** The first few, shown as bottom tabs on phones. */
  tabs: PageId[];
  /** The rest, opened from More on phones. */
  more: PageId[];
}

/**
 * Built from permissions, never from role names. The server still checks every request. `closed`
 * are the pages this deployment does not have.
 */
export function menuFor(permissions: Iterable<string>, closed: readonly PageId[] = []): Menu {
  const held = new Set(permissions);
  const permitted = menuEntries.filter(
    (entry) =>
      !closed.includes(entry.page) &&
      held.has(entry.permission) &&
      (!("also" in entry) || held.has(entry.also)) &&
      (!("unless" in entry) || !held.has(entry.unless)),
  );
  const all = [...new Set<PageId>(permitted.map(({ page }) => page))];
  return { all, tabs: all.slice(0, TAB_COUNT), more: all.slice(TAB_COUNT) };
}

export function canOpen(page: PageId, permissions: Iterable<string>): boolean {
  return menuFor(permissions).all.includes(page);
}

/**
 * Whoever answers for the parcels of every seller reads them in other words than the seller. An
 * administrator does not see parcels, so this leaves them out.
 */
export function isOurStaff(permissions: readonly string[]): boolean {
  return permissions.includes("approvals.decide");
}

export function isPageId(value: unknown): value is PageId {
  return typeof value === "string" && Object.hasOwn(pages, value);
}
