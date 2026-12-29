import { accountScreen } from "./account";
import { balanceScreen } from "./balance";
import { bookingScreen } from "./booking";
import { casesScreen } from "./cases";
import { draftsScreen } from "./drafts";
import { firstHomeScreen } from "./firstHome";
import { homeScreen } from "./home";
import { buyerLinkScreen } from "./buyerLink";
import { labelScreen } from "./label";
import { notificationChoicesScreen } from "./notificationChoices";
import { notificationsScreen } from "./notifications";
import { organisationScreen } from "./organisation";
import { parcelDetailScreen } from "./parcelDetail";
import { parcelListScreen } from "./parcelList";
import { payFeeScreen } from "./payFee";
import { payOnDeliveryScreen } from "./payOnDelivery";
import { recipientsScreen } from "./recipients";
import { registrationScreen } from "./registration";
import { registrationStatusScreen } from "./registrationStatus";
import { returnsScreen } from "./returns";
import { signInScreen } from "./signIn";
import { statementsScreen } from "./statements";
import { teamScreen } from "./team";
import type { DemoScreen, DemoState } from "./types";

export const demoScreens = {
  A1: signInScreen,
  A2: parcelListScreen,
  A3: parcelDetailScreen,
  A4: bookingScreen,
  B1: registrationScreen,
  B1status: registrationStatusScreen,
  B2: firstHomeScreen,
  C1: homeScreen,
  C2: draftsScreen,
  C3: recipientsScreen,
  C4: labelScreen,
  C4link: buyerLinkScreen,
  C5: returnsScreen,
  C6: casesScreen,
  C7: notificationsScreen,
  D1: payFeeScreen,
  D2: balanceScreen,
  D3: payOnDeliveryScreen,
  D4: statementsScreen,
  E1: organisationScreen,
  E2: teamScreen,
  E3: notificationChoicesScreen,
  E4: accountScreen,
} as const satisfies Record<string, DemoScreen>;

export type DemoScreenId = keyof typeof demoScreens;
export const DEMO_SCREEN_IDS = Object.keys(demoScreens) as DemoScreenId[];

export function screenStates(id: DemoScreenId): [string, DemoState][] {
  return Object.entries(demoScreens[id].states);
}

/** The state asked for, or the first one of the screen. */
export function screenState(id: DemoScreenId, wanted: unknown): string {
  const names = screenStates(id).map(([name]) => name);
  return names.find((name) => name === wanted) ?? names[0] ?? "";
}

interface Target {
  id: DemoScreenId;
  state?: string;
  /** The same address means another page to people who are not sellers. */
  isSellersOnly?: true;
}

const addresses: readonly (readonly [RegExp, Target])[] = [
  [/^\/home$/, { id: "C1" }],
  [/^\/parcels$/, { id: "A2" }],
  [/^\/parcels\/[^/]+$/, { id: "A3" }],
  [/^\/book$/, { id: "A4" }],
  [/^\/parcels\/[^/]+\/label$/, { id: "C4" }],
  [/^\/parcels\/[^/]+\/link$/, { id: "C4link" }],
  [/^\/returns$/, { id: "C5" }],
  [/^\/registration$/, { id: "B1status" }],
  [/^\/sign-in$/, { id: "A1" }],
  [/^\/cases$/, { isSellersOnly: true, id: "C6" }],
  [/^\/cases\/new$/, { isSellersOnly: true, id: "C6", state: "pickParcel" }],
  [/^\/cases\/[^/]+$/, { isSellersOnly: true, id: "C6", state: "case" }],
  [/^\/notifications$/, { isSellersOnly: true, id: "C7" }],
  [/^\/pay-on-delivery$/, { id: "D3" }],
  [/^\/organisation$/, { isSellersOnly: true, id: "E1" }],
  [/^\/organisation\/till$/, { isSellersOnly: true, id: "E1", state: "changeTill" }],
  [/^\/organisation\/edit$/, { isSellersOnly: true, id: "E1", state: "editDetails" }],
  [/^\/money$/, { isSellersOnly: true, id: "D2" }],
  [/^\/money\/pay$/, { isSellersOnly: true, id: "D1" }],
  [/^\/money\/statements$/, { isSellersOnly: true, id: "D4" }],
  [/^\/team$/, { isSellersOnly: true, id: "E2" }],
  [/^\/account$/, { id: "E4" }],
  [/^\/account\/password$/, { id: "E4", state: "password" }],
  [/^\/drafts$/, { id: "C2" }],
  [/^\/recipients$/, { id: "C3" }],
  [/^\/recipients\/new$/, { id: "C3", state: "add" }],
  [/^\/recipients\/[^/]+$/, { id: "C3", state: "editing" }],
];

/** The screen that answers an address of the app. Null when the demo has none for it. */
export function screenAt(path: string): Target | null {
  const [address = ""] = path.split("?");
  return addresses.find(([pattern]) => pattern.test(address))?.[1] ?? null;
}
