import type { HelpKind } from "../screens/me";
import type { RiderTab } from "../ui/field";

/** Pages that riders and shops share. */
export type CommonRoute =
  | {
      readonly name: "records" | "clock" | "myRecord" | "notices" | "settings" | "signOut" | "what";
    }
  | { readonly name: "record"; readonly sequence: number }
  | { readonly name: "help"; readonly kind: HelpKind | null };

export type Route =
  | CommonRoute
  | { readonly name: RiderTab }
  | { readonly name: "scan" }
  | { readonly name: "parcel"; readonly parcelId: string; readonly scannedAt?: number }
  /** `scannedAt` is the phone's elapsed time when this parcel was last in front of the camera. */
  | { readonly name: "deliver"; readonly parcelId: string; readonly scannedAt?: number }
  | {
      readonly name: "collect";
      readonly jobId: string | null;
      readonly parcelId: string | null;
      readonly purpose: "COLLECT" | "RETURN";
    }
  | {
      readonly name: "couldNot";
      readonly parcelId: string;
      readonly start: "ASK" | "NOBODY" | "UNSAFE" | "NOT_ORDERED";
    }
  | { readonly name: "job"; readonly jobId: string }
  | { readonly name: "offer"; readonly offerId: string }
  | { readonly name: "shift" | "endDay" | "missing" | "hub" | "paper" | "copyList" }
  | { readonly name: "handIn"; readonly parcelIds?: readonly string[] }
  | { readonly name: "visits" }
  | { readonly name: "visit"; readonly id: string }
  | { readonly name: "trip"; readonly tripId: string }
  /** `round` counts the squares of a load that is too large for one. */
  | { readonly name: "loadTrip"; readonly tripId: string; readonly round?: number }
  /** `ticket` is a square that was scanned before the page opened. */
  | { readonly name: "takeFrom"; readonly ticket?: string }
  | {
      readonly name: "soon";
      readonly title: "more.earnings" | "more.vehicle" | "more.papers";
    };

interface Named {
  readonly name: string;
}

/** Never empty. The first one is always a tab. */
export type Stack<Page extends Named = Route> = readonly [Page, ...Page[]];

export const top = <Page extends Named>(stack: Stack<Page>): Page => stack.at(-1) ?? stack[0];

const isSame = (one: Named, other: Named) => JSON.stringify(one) === JSON.stringify(other);

/** Opening what is already open changes nothing, so a double press cannot stack a page twice. */
export function open<Page extends Named>(stack: Stack<Page>, page: Page): Stack<Page> {
  return isSame(top(stack), page) ? stack : [...stack, page];
}

/** Takes the place of the current page, for a step that must not be gone back to. */
export function swap<Page extends Named>(stack: Stack<Page>, page: Page): Stack<Page> {
  const [first, ...rest] = stack;
  return rest.length === 0 ? [first, page] : [first, ...rest.slice(0, -1), page];
}

/** From another tab back leads to Today, and from Today out of the app. */
export function back<Page extends Named>(stack: Stack<Page>, home: Page): Stack<Page> | null {
  const [first, ...rest] = stack;
  if (rest.length > 0) return [first, ...rest.slice(0, -1)];
  return first.name === home.name ? null : [home];
}
