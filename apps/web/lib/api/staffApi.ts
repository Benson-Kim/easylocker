import type {
  ColleaguesView,
  DenialByCall,
  DeniedView,
  HandedOver,
  OurWordOnParcelView,
  PutDown,
  Resolution,
  TaskCountsView,
  TeamsView,
  RequestVersion,
  ApprovalVersion,
  DeviceStep,
  ExceptionStep,
  LocationVersion,
  StaffDecisionBody,
  SuspendDevice,
  ActivationRequestPage,
  ActivationRequestView,
  ApprovalPage,
  ApprovalView,
  AppFeaturesLocationsRouterLocationView as LocationView,
  AreaList,
  CallsView,
  CorrectionView,
  DevicePageView,
  DeviceView,
  DocumentView,
  ExceptionOrder,
  ExceptionPageView,
  ExceptionView,
  GapClosed,
  GrantItem,
  GrantPage,
  HoldPage,
  LocationPage,
  MemberPageView,
  MemberView,
  NewCorrection,
  NewLocation,
  NewMember,
  NewSettingRequest,
  NewStaffRequest,
  OccupancyView,
  PointTermsView,
  ParcelStanding,
  RecipientContact,
  ReplaceRequest,
  ResendRequest,
  ReturnRequest,
  RevokeDevice,
  RiderChoice,
  ScheduleReplacement,
  ScheduleView,
  SellerLimitsView,
  SellerPage,
  SellerView,
  SettingChangePage,
  SettingList,
  SettingRequestPage,
  SettingRequestView,
  SettingUpdate,
  SettingView,
  StaffConflictPageView,
  StaffHistoryView,
  StaffNoticePageView,
  StaffNoticeView,
  StaffPageView,
  StaffPersonView,
  StaffRequestPageView,
  StaffRequestView,
  StaffState,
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
interface SecondPersonAsked {
  kind: string;
  subject_id: string;
  reason: string;
}

type Query<Filters> = PageQuery & Partial<Filters>;

/** The calls of our own staff. Kept out of the client that every seller downloads. */
export function staffApi({ read, write }: Pick<ApiClient, "read" | "write">) {
  const id = encodeURIComponent;
  /** A step on one record, asked about the version the person saw. */
  /** `Body` is what the server's contract asks for, so that a new field there is missed here. */
  const step =
    <Answer, Body extends Versioned>(collection: string, name: string) =>
    (recordId: string, body: Body, key: string) =>
      write<Answer>("POST", `/${collection}/${id(recordId)}/${name}`, key, body);

  return {
    problems: (
      query: Query<{
        status: string;
        kind: string;
        device_id: string;
        parcel_id: string;
        reviewer_id: string;
        nobody_on_it: boolean;
        sort: ExceptionOrder;
      }>,
      signal: AbortSignal,
    ) => read<ExceptionPageView>("/custody-exceptions", signal, { ...query }),
    problem: (problemId: string, signal: AbortSignal) =>
      read<ExceptionView>(`/custody-exceptions/${id(problemId)}`, signal),
    /** Private numbers. Written down with who asked. */
    whomToCall: (problemId: string, signal: AbortSignal) =>
      read<CallsView>(`/custody-exceptions/${id(problemId)}/calls`, signal),
    takeProblem: step<ExceptionView, ExceptionStep>("custody-exceptions", "review"),
    passUpProblem: step<ExceptionView, ExceptionStep>("custody-exceptions", "escalate"),
    settleProblem: (problemId: string, body: Resolution, key: string) =>
      write<ExceptionView>("POST", `/custody-exceptions/${id(problemId)}/resolve`, key, body),
    problemCounts: (signal: AbortSignal) =>
      read<TaskCountsView>("/custody-exceptions/counts", signal),
    whoCanTake: (signal: AbortSignal) => read<ColleaguesView>("/custody-exceptions/people", signal),
    handOverProblem: step<ExceptionView, HandedOver>("custody-exceptions", "hand-over"),
    putDownProblem: step<ExceptionView, PutDown>("custody-exceptions", "put-down"),
    ourWord: (parcelId: string, signal: AbortSignal) =>
      read<OurWordOnParcelView>(`/parcels/${id(parcelId)}/our-word`, signal),
    neverGotIt: (parcelId: string, body: DenialByCall, key: string) =>
      write<DeniedView>("POST", `/parcels/${id(parcelId)}/not-received`, key, body),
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
    approve: step<ApprovalView, ApprovalVersion>("approvals", "approve"),
    decline: step<ApprovalView, ApprovalVersion>("approvals", "decline"),
    /** Written down with who asked, and counted. Only for somebody who wants to call or write. */
    contact: (parcelId: string, signal: AbortSignal) =>
      read<RecipientContact>(`/parcels/${id(parcelId)}/recipient-contact`, signal),
    correction: (correctionId: string, signal: AbortSignal) =>
      read<CorrectionView>(`/custody-corrections/${id(correctionId)}`, signal),
    writeCorrection: (body: NewCorrection, key: string) =>
      write<CorrectionView>("POST", "/custody-corrections", key, body),
    applyCorrection: (
      correctionId: string,
      body: Versioned & { approval_id: string },
      key: string,
    ) => write<CorrectionView>("POST", `/custody-corrections/${id(correctionId)}/apply`, key, body),
    sendBack: (parcelId: string, body: ReturnRequest, key: string) =>
      write<ParcelStanding>("POST", `/parcels/${id(parcelId)}/return`, key, body),
    giveToRider: (parcelId: string, body: RiderChoice, key: string) =>
      write<ParcelStanding>("POST", `/parcels/${id(parcelId)}/rider`, key, body),
    members: (organisationId: string, query: PageQuery, signal: AbortSignal) =>
      read<MemberPageView>(`/organisations/${id(organisationId)}/members`, signal, { ...query }),
    openings: (query: Query<{ status: string; location_id: string }>, signal: AbortSignal) =>
      read<ActivationRequestPage>("/activation-requests", signal, { ...query }),
    opening: (requestId: string, signal: AbortSignal) =>
      read<ActivationRequestView>(`/activation-requests/${id(requestId)}`, signal),
    approveOpening: step<ActivationRequestView, LocationVersion>("activation-requests", "approve"),
    declineOpening: step<ActivationRequestView, LocationVersion>("activation-requests", "decline"),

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
    openPlace: step<LocationView, LocationVersion>("locations", "activate"),
    askOpening: (placeId: string, body: Versioned & { reason: string }, key: string) =>
      write<ActivationRequestView>(
        "POST",
        `/locations/${id(placeId)}/activation-requests`,
        key,
        body,
      ),
    closePlace: step<OccupancyView, LocationVersion>("locations", "drain"),
    reportFault: step<LocationView, LocationVersion>("locations", "report-fault"),
    clearFault: step<LocationView, LocationVersion>("locations", "clear-fault"),

    devices: (
      query: Query<{ kind: string; status: string; flagged: boolean; silent_hours: number }>,
      signal: AbortSignal,
    ) => read<DevicePageView>("/devices", signal, { ...query }),
    device: (deviceId: string, signal: AbortSignal) =>
      read<DeviceView>(`/devices/${id(deviceId)}`, signal),
    approveDevice: step<DeviceView, DeviceStep>("devices", "approve"),
    holdDevice: step<DeviceView, SuspendDevice>("devices", "suspend"),
    releaseDevice: step<DeviceView, DeviceStep>("devices", "reactivate"),
    revokeDevice: (deviceId: string, body: RevokeDevice, key: string) =>
      write<DeviceView>("POST", `/devices/${id(deviceId)}/revoke`, key, body),

    settings: (query: { location_id?: string | null }, signal: AbortSignal) =>
      read<SettingList>("/settings", signal, { ...query }),
    setting: (name: string, query: { location_id?: string | null }, signal: AbortSignal) =>
      read<SettingView>(`/settings/${id(name)}`, signal, { ...query }),
    settingHistory: (
      name: string,
      query: PageQuery & { location_id?: string | null },
      signal: AbortSignal,
    ) => read<SettingChangePage>(`/settings/${id(name)}/history`, signal, { ...query }),
    changeSetting: (name: string, body: SettingUpdate, key: string) =>
      write<SettingView>("PUT", `/settings/${id(name)}`, key, body),
    staff: (
      query: Query<{ search: string; role: string; state: StaffState }>,
      signal: AbortSignal,
    ) => read<StaffPageView>("/staff", signal, { ...query }),
    staffPerson: (personId: string, signal: AbortSignal) =>
      read<StaffPersonView>(`/staff/${id(personId)}`, signal),
    staffHistory: (personId: string, query: PageQuery, signal: AbortSignal) =>
      read<StaffHistoryView>(`/staff/${id(personId)}/history`, signal, { ...query }),
    staffTeams: (signal: AbortSignal) => read<TeamsView>("/staff-teams", signal),
    staffRequests: (query: Query<{ status: string }>, signal: AbortSignal) =>
      read<StaffRequestPageView>("/staff-requests", signal, { ...query }),
    staffRequest: (requestId: string, signal: AbortSignal) =>
      read<StaffRequestView>(`/staff-requests/${id(requestId)}`, signal),
    askStaff: (body: NewStaffRequest, key: string) =>
      write<StaffRequestView>("POST", "/staff-requests", key, body),
    approveStaff: step<StaffRequestView, StaffDecisionBody>("staff-requests", "approve"),
    declineStaff: step<StaffRequestView, StaffDecisionBody>("staff-requests", "decline"),
    staffNotices: (query: Query<{ seen: boolean }>, signal: AbortSignal) =>
      read<StaffNoticePageView>("/staff-notices", signal, { ...query }),
    seeStaffNotice: step<StaffNoticeView, StaffDecisionBody>("staff-notices", "seen"),
    addMember: (organisationId: string, body: NewMember, key: string) =>
      write<MemberView>("POST", `/organisations/${id(organisationId)}/members`, key, body),
    removeMember: (
      organisationId: string,
      memberId: string,
      body: Versioned & { reason: string },
      key: string,
    ) =>
      write<MemberView>(
        "POST",
        `/organisations/${id(organisationId)}/members/${id(memberId)}/remove`,
        key,
        body,
      ),
    staffConflicts: (query: PageQuery, signal: AbortSignal) =>
      read<StaffConflictPageView>("/staff-conflicts", signal, { ...query }),
    settingRequests: (query: Query<{ status: string }>, signal: AbortSignal) =>
      read<SettingRequestPage>("/setting-requests", signal, { ...query }),
    settingRequest: (requestId: string, signal: AbortSignal) =>
      read<SettingRequestView>(`/setting-requests/${id(requestId)}`, signal),
    askSetting: (body: NewSettingRequest, key: string) =>
      write<SettingRequestView>("POST", "/setting-requests", key, body),
    approveSetting: step<SettingRequestView, RequestVersion>("setting-requests", "approve"),
    declineSetting: step<SettingRequestView, RequestVersion>("setting-requests", "decline"),
  };
}

export type StaffApi = ReturnType<typeof staffApi>;
