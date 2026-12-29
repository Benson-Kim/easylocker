import { bookingScreen } from "./booking";
import { casesScreen } from "./cases";
import { draftsScreen } from "./drafts";
import { firstHomeScreen } from "./firstHome";
import { homeScreen } from "./home";
import { labelScreen } from "./label";
import { notificationsScreen } from "./notifications";
import { organisationScreen } from "./organisation";
import { parcelDetailScreen } from "./parcelDetail";
import { parcelListScreen } from "./parcelList";
import { payOnDeliveryScreen } from "./payOnDelivery";
import { recipientsScreen } from "./recipients";
import { registrationScreen } from "./registration";
import { registrationStatusScreen } from "./registrationStatus";
import { returnsScreen } from "./returns";
import { signInScreen } from "./signIn";
import { approvalScreen, approvalsScreen } from "../staff/approvals";
import { dashboardScreen } from "../staff/dashboard";
import { deviceScreen, devicesScreen } from "../staff/devices";
import { findScreen, staffParcelScreen } from "../staff/parcels";
import {
  placeAddScreen,
  placeHoursScreen,
  placeScreen,
  placesScreen,
  placeTermsScreen,
} from "../staff/places";
import { problemScreen, problemsScreen } from "../staff/problems";
import { sellerScreen, sellersScreen } from "../staff/sellers";
import { noticesScreen } from "../staff/notices";
import { withMeScreen } from "../staff/withMe";
import { correctHolderScreen, giveToRiderScreen } from "../staff/holders";
import { askRoleScreen, peopleScreen, personScreen } from "../staff/people";
import { settingScreen, settingsScreen } from "../staff/settings";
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
  C5: returnsScreen,
  C6: casesScreen,
  C7: notificationsScreen,
  D3: payOnDeliveryScreen,
  E1: organisationScreen,
  problems: problemsScreen,
  problem: problemScreen,
  find: findScreen,
  staffParcel: staffParcelScreen,
  approvals: approvalsScreen,
  approval: approvalScreen,
  dashboard: dashboardScreen,
  sellers: sellersScreen,
  seller: sellerScreen,
  places: placesScreen,
  place: placeScreen,
  placeHours: placeHoursScreen,
  placeTerms: placeTermsScreen,
  placeAdd: placeAddScreen,
  devices: devicesScreen,
  device: deviceScreen,
  settings: settingsScreen,
  setting: settingScreen,
  correctHolder: correctHolderScreen,
  giveToRider: giveToRiderScreen,
  people: peopleScreen,
  person: personScreen,
  askRole: askRoleScreen,
  notices: noticesScreen,
  withMe: withMeScreen,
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
  /** Our own staff have a page of their own at an address that sellers use too. */
  isStaffOnly?: true;
}

const addresses: readonly (readonly [RegExp, Target])[] = [
  [/^\/problems$/, { id: "problems" }],
  [/^\/find$/, { id: "find" }],
  [/^\/places$/, { id: "places" }],
  [/^\/places\/new$/, { id: "placeAdd" }],
  [/^\/places\/[^/]+\/hours$/, { id: "placeHours" }],
  [/^\/places\/[^/]+\/terms$/, { id: "placeTerms" }],
  [/^\/places\/[^/]+$/, { id: "place" }],
  [/^\/devices$/, { id: "devices" }],
  [/^\/devices\/[^/]+$/, { id: "device" }],
  [/^\/settings$/, { id: "settings" }],
  [/^\/settings\/[^/]+$/, { id: "setting" }],
  [/^\/notices$/, { id: "notices" }],
  [/^\/users$/, { id: "people" }],
  [/^\/users\/new$/, { id: "askRole" }],
  [/^\/users\/[^/]+\/role$/, { id: "askRole", state: "changeRole" }],
  [/^\/users\/[^/]+$/, { id: "person" }],
  [/^\/sellers$/, { id: "sellers" }],
  [/^\/sellers\/[^/]+$/, { id: "seller" }],
  [/^\/dashboard$/, { id: "dashboard" }],
  [/^\/parcels\/[^/]+\/correct$/, { id: "correctHolder", isStaffOnly: true }],
  [/^\/parcels\/[^/]+\/rider$/, { id: "giveToRider", isStaffOnly: true }],
  [/^\/parcels\/[^/]+$/, { id: "staffParcel", isStaffOnly: true }],
  [/^\/approvals$/, { id: "approvals" }],
  [/^\/approvals\/person\/[^/]+$/, { id: "approval", state: "forYouPerson" }],
  [/^\/approvals\/setting\/[^/]+$/, { id: "approval", state: "forYouSetting" }],
  [/^\/approvals\/opening\/[^/]+$/, { id: "approval", state: "forYouPlace" }],
  [/^\/approvals\/[^/]+$/, { id: "approval" }],
  [/^\/problems\/[^/]+$/, { id: "problem" }],
  [/^\/home$/, { id: "C1" }],
  [/^\/parcels$/, { id: "A2" }],
  [/^\/parcels\/[^/]+$/, { id: "A3" }],
  [/^\/book$/, { id: "A4" }],
  [/^\/parcels\/[^/]+\/label$/, { id: "C4" }],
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
  [/^\/drafts$/, { id: "C2" }],
  [/^\/recipients$/, { id: "C3" }],
  [/^\/recipients\/new$/, { id: "C3", state: "add" }],
  [/^\/recipients\/[^/]+$/, { id: "C3", state: "editing" }],
];

/** The screen that answers an address of the app. Null when the demo has none for it. */
export function screenAt(path: string, isStaff = false): Target | null {
  const [address = ""] = path.split("?");
  return (
    addresses.find(
      ([pattern, target]) => pattern.test(address) && (isStaff || !target.isStaffOnly),
    )?.[1] ?? null
  );
}
