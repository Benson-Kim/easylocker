import type { HelpKind } from "../screens/me";
import type { Tab } from "../ui/field";

export type Route =
  | { readonly name: Tab }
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
  | { readonly name: "records" | "clock" | "myRecord" | "notices" | "settings" | "signOut" }
  | { readonly name: "record"; readonly sequence: number }
  | { readonly name: "shift" | "endDay" | "what" | "missing" }
  | { readonly name: "help"; readonly kind: HelpKind | null }
  | {
      readonly name: "soon";
      readonly title:
        "more.earnings" | "more.vehicle" | "more.papers" | "more.paper" | "end.handIn";
    };

/** Never empty. The first one is always a tab. */
export type Stack = readonly [Route, ...Route[]];

export const START: Stack = [{ name: "today" }];

export const top = (stack: Stack): Route => stack.at(-1) ?? stack[0];

const isSame = (one: Route, other: Route) => JSON.stringify(one) === JSON.stringify(other);

/** Opening what is already open changes nothing, so a double press cannot stack a page twice. */
export function open(stack: Stack, route: Route): Stack {
  return isSame(top(stack), route) ? stack : [...stack, route];
}

/** Takes the place of the current page, for a step that must not be gone back to. */
export function swap(stack: Stack, route: Route): Stack {
  const [first, ...rest] = stack;
  return rest.length === 0 ? [first, route] : [first, ...rest.slice(0, -1), route];
}

/** From another tab back leads to Today, and from Today out of the app. */
export function back(stack: Stack): Stack | null {
  const [first, ...rest] = stack;
  if (rest.length > 0) return [first, ...rest.slice(0, -1)];
  return first.name === "today" ? null : START;
}

export const toTab = (tab: Tab): Stack => [{ name: tab }];
