import type {
  ActivationRequestPage,
  ActivationRequestView,
  ApprovalPage,
  ApprovalView,
  AppFeaturesLocationsRouterLocationView as LocationView,
  AreaList,
  DevicePageView,
  DeviceView,
  DocumentView,
  ExceptionPageView,
  ExceptionView,
  GapClosed,
  GrantItem,
  GrantPage,
  HoldPage,
  LocationPage,
  NewLocation,
  OccupancyView,
  PointTermsView,
  ReplaceRequest,
  ResendRequest,
  RevokeDevice,
  ScheduleReplacement,
  ScheduleView,
  SellerLimitsView,
  SellerPage,
  SellerView,
  SettingChangePage,
  SettingList,
  SettingUpdate,
  SettingView,
  TermsReplacement,
} from "@easylocker/contracts";

import type { ApiClient } from "./client";

export interface PageQuery {
  limit?: number;
  cursor?: string | null;
}
interface Versioned {
  version: number;
}
/** What a server that asks two people takes. The older one refuses what it does not know. */
interface ProblemSettled {
  version: number;
  ruling: string;
  resolution: string;
  approval_id?: string;
}
interface SecondPersonAsked {
  kind: string;
  subject_id: string;
  reason: string;
}

/** A server that asks two people about some settings says which. The older one says nothing. */
type SettingSeen = SettingView & { needs_two_people?: boolean };
type SettingChangesSeen = Omit<SettingChangePage, "items"> & {
  items: (SettingChangePage["items"][number] & { approved_by?: string | null })[];
};
/** One item for each role that a person holds. */
interface MemberItem {
  id: string;
  user_id: string;
  full_name: string;
  phone: string | null;
  role: string;
  status: string;
  version: number;
  created_at: string;
}
interface StaffConflictItem {
  id: string;
  full_name: string;
  roles: string[];
  organisations: { id: string; name: string; kind: string; status: string; roles: string[] }[];
}
interface PageOf<Item> {
  as_of: string;
  items: Item[];
  next_cursor: string | null;
}
interface SettingAsked extends SettingUpdate {
  name: string;
  reason: string;
}
interface SettingRequestItem {
  id: string;
  version: number;
  name: string;
  organisation_id: string | null;
  location_id: string | null;
  value: boolean | number | string;
  setting_version: number;
  effective_from: string | null;
  reason: string;
  status: "open" | "approved" | "declined" | "lapsed";
  requested_by: string;
  created_at: string;
  expires_at: string;
  decided_by: string | null;
  decided_at: string | null;
}
type SettingRequestView = SettingRequestItem & { as_of: string };

type Query<Filters> = PageQuery & Partial<Filters>;

/** The calls of our own staff. Kept out of the client that every seller downloads. */
export function staffApi({ read, write }: Pick<ApiClient, "read" | "write">) {
  const id = encodeURIComponent;
  /** A step on one record, asked about the version the person saw. */
  const step =
    <Answer>(collection: string, name: string) =>
    (recordId: string, body: Versioned, key: string) =>
      write<Answer>("POST", `/${collection}/${id(recordId)}/${name}`, key, body);

  return {
    problems: (
      query: Query<{ status: string; kind: string; device_id: string; parcel_id: string }>,
      signal: AbortSignal,
    ) => read<ExceptionPageView>("/custody-exceptions", signal, { ...query }),
    problem: (problemId: string, signal: AbortSignal) =>
      read<ExceptionView>(`/custody-exceptions/${id(problemId)}`, signal),
    takeProblem: step<ExceptionView>("custody-exceptions", "review"),
    passUpProblem: step<ExceptionView>("custody-exceptions", "escalate"),
    settleProblem: (problemId: string, body: ProblemSettled, key: string) =>
      write<ExceptionView>("POST", `/custody-exceptions/${id(problemId)}/resolve`, key, body),
    closeGap: (
      deviceId: string,
      body: { first_missing: number; last_missing: number; reason: string },
      key: string,
    ) => write<GapClosed>("POST", `/devices/${id(deviceId)}/close-gap`, key, body),

    codes: (parcelId: string, query: PageQuery, signal: AbortSignal) =>
      read<GrantPage>(`/parcels/${id(parcelId)}/access-grants`, signal, { ...query }),
    resendCode: (grantId: string, body: ResendRequest, key: string) =>
      write<GrantItem>("POST", `/access-grants/${id(grantId)}/resend`, key, body),
    replaceCode: (grantId: string, body: ReplaceRequest, key: string) =>
      write<GrantItem>("POST", `/access-grants/${id(grantId)}/replace`, key, body),

    approvals: (query: Query<{ status: string; kind: string }>, signal: AbortSignal) =>
      read<ApprovalPage>("/approvals", signal, { ...query }),
    approval: (approvalId: string, signal: AbortSignal) =>
      read<ApprovalView>(`/approvals/${id(approvalId)}`, signal),
    askApproval: (body: SecondPersonAsked, key: string) =>
      write<ApprovalView>("POST", "/approvals", key, body),
    approve: step<ApprovalView>("approvals", "approve"),
    decline: step<ApprovalView>("approvals", "decline"),
    openings: (query: Query<{ status: string; location_id: string }>, signal: AbortSignal) =>
      read<ActivationRequestPage>("/activation-requests", signal, { ...query }),
    opening: (requestId: string, signal: AbortSignal) =>
      read<ActivationRequestView>(`/activation-requests/${id(requestId)}`, signal),
    approveOpening: step<ActivationRequestView>("activation-requests", "approve"),
    declineOpening: step<ActivationRequestView>("activation-requests", "decline"),

    sellers: (query: Query<{ status: string }>, signal: AbortSignal) =>
      read<SellerPage>("/sellers", signal, { ...query }),
    seller: (sellerId: string, signal: AbortSignal) =>
      read<SellerView>(`/sellers/${id(sellerId)}`, signal),
    decideSeller: (
      decision: "approve" | "reject" | "suspend" | "reinstate",
      sellerId: string,
      body: Versioned & { reason: string },
      key: string,
    ) => write<SellerView>("POST", `/sellers/${id(sellerId)}/${decision}`, key, body),
    answerPaper: (
      answer: "accept" | "reject",
      sellerId: string,
      documentId: string,
      body: Versioned,
      key: string,
    ) =>
      write<DocumentView>(
        "POST",
        `/sellers/${id(sellerId)}/documents/${id(documentId)}/${answer}`,
        key,
        body,
      ),
    sellerLimits: (sellerId: string, signal: AbortSignal) =>
      read<SellerLimitsView>(`/seller-limits/${id(sellerId)}`, signal),

    areas: (signal: AbortSignal) => read<AreaList>("/areas", signal),
    places: (query: Query<{ kind: string; status: string; area: string }>, signal: AbortSignal) =>
      read<LocationPage>("/locations", signal, { ...query }),
    addPlace: (body: NewLocation, key: string) =>
      write<LocationView>("POST", "/locations", key, body),
    place: (placeId: string, signal: AbortSignal) =>
      read<LocationView>(`/locations/${id(placeId)}`, signal),
    occupancy: (placeId: string, signal: AbortSignal) =>
      read<OccupancyView>(`/locations/${id(placeId)}/occupancy`, signal),
    holds: (placeId: string, query: PageQuery, signal: AbortSignal) =>
      read<HoldPage>(`/locations/${id(placeId)}/holds`, signal, { ...query }),
    openingHours: (placeId: string, signal: AbortSignal) =>
      read<ScheduleView>(`/locations/${id(placeId)}/opening-hours`, signal),
    setOpeningHours: (placeId: string, body: ScheduleReplacement, key: string) =>
      write<ScheduleView>("PUT", `/locations/${id(placeId)}/opening-hours`, key, body),
    terms: (placeId: string, signal: AbortSignal) =>
      read<PointTermsView>(`/locations/${id(placeId)}/terms`, signal),
    setTerms: (placeId: string, body: TermsReplacement, key: string) =>
      write<PointTermsView>("PUT", `/locations/${id(placeId)}/terms`, key, body),
    openPlace: step<LocationView>("locations", "activate"),
    askOpening: (placeId: string, body: Versioned & { reason: string }, key: string) =>
      write<ActivationRequestView>(
        "POST",
        `/locations/${id(placeId)}/activation-requests`,
        key,
        body,
      ),
    closePlace: step<OccupancyView>("locations", "drain"),
    reportFault: step<LocationView>("locations", "report-fault"),
    clearFault: step<LocationView>("locations", "clear-fault"),

    devices: (
      query: Query<{ kind: string; status: string; flagged: boolean; silent_hours: number }>,
      signal: AbortSignal,
    ) => read<DevicePageView>("/devices", signal, { ...query }),
    device: (deviceId: string, signal: AbortSignal) =>
      read<DeviceView>(`/devices/${id(deviceId)}`, signal),
    approveDevice: step<DeviceView>("devices", "approve"),
    holdDevice: step<DeviceView>("devices", "suspend"),
    releaseDevice: step<DeviceView>("devices", "reactivate"),
    revokeDevice: (deviceId: string, body: RevokeDevice, key: string) =>
      write<DeviceView>("POST", `/devices/${id(deviceId)}/revoke`, key, body),

    settings: (query: { location_id?: string | null }, signal: AbortSignal) =>
      read<Omit<SettingList, "items"> & { items: Omit<SettingSeen, "as_of">[] }>(
        "/settings",
        signal,
        { ...query },
      ),
    setting: (name: string, query: { location_id?: string | null }, signal: AbortSignal) =>
      read<SettingSeen>(`/settings/${id(name)}`, signal, { ...query }),
    settingHistory: (
      name: string,
      query: PageQuery & { location_id?: string | null },
      signal: AbortSignal,
    ) => read<SettingChangesSeen>(`/settings/${id(name)}/history`, signal, { ...query }),
    changeSetting: (name: string, body: SettingUpdate & { reason?: string }, key: string) =>
      write<SettingView>("PUT", `/settings/${id(name)}`, key, body),
    members: (organisationId: string, query: PageQuery, signal: AbortSignal) =>
      read<PageOf<MemberItem>>(`/organisations/${id(organisationId)}/members`, signal, {
        ...query,
      }),
    removeMember: (
      organisationId: string,
      memberId: string,
      body: Versioned & { reason: string },
      key: string,
    ) =>
      write<MemberItem>(
        "POST",
        `/organisations/${id(organisationId)}/members/${id(memberId)}/remove`,
        key,
        body,
      ),
    staffConflicts: (query: PageQuery, signal: AbortSignal) =>
      read<PageOf<StaffConflictItem>>("/staff-conflicts", signal, { ...query }),
    settingRequests: (query: Query<{ status: string }>, signal: AbortSignal) =>
      read<PageOf<SettingRequestItem>>("/setting-requests", signal, { ...query }),
    settingRequest: (requestId: string, signal: AbortSignal) =>
      read<SettingRequestView>(`/setting-requests/${id(requestId)}`, signal),
    askSetting: (body: SettingAsked, key: string) =>
      write<SettingRequestView>("POST", "/setting-requests", key, body),
    approveSetting: step<SettingRequestView>("setting-requests", "approve"),
    declineSetting: step<SettingRequestView>("setting-requests", "decline"),
  };
}

export type StaffApi = ReturnType<typeof staffApi>;
