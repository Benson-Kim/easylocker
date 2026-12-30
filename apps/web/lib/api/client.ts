import type {
  Account,
  Addresses,
  Answers,
  Areas,
  CollectionAddress,
  Destinations,
  Invitations,
  Organisations,
  Parcels,
  PayOnDelivery,
  Quotes,
  Recipients,
  RefusedGoods,
  Session,
  SignIn,
} from "@easylocker/contracts";

import type { Clock } from "../clock/ClockProvider";
import { ApiFailure } from "./failure";
import { EXPECTED_ORGANISATION, ORGANISATION_CHANGED, readProblem, unreachable } from "./problem";

/** Longer than the proxy waits for the API, so its answer arrives first. */
const TIMEOUT_MS = 25_000;
const BASE = "/api";

type QueryValue = string | number | boolean | null | undefined | readonly string[];

function queryString(query: Record<string, QueryValue>): string {
  const params = new URLSearchParams();
  for (const [name, value] of Object.entries(query)) {
    if (value === null || value === undefined) continue;
    for (const one of Array.isArray(value) ? value : [value]) params.append(name, String(one));
  }
  const text = params.toString();
  return text ? `?${text}` : "";
}

/** The organisation a page shows. The session can move to another one under it. */
export interface ShownOrganisation {
  id: string;
  /** Called when the server says the person is in another one now. */
  onChanged: () => void;
  /** Settles once the person is back in this one. Rejects when the page stops waiting. */
  whenBack: (signal: AbortSignal) => Promise<void>;
}

export interface ClientTools {
  fetch: typeof fetch;
  clock: Clock;
  shown?: ShownOrganisation;
}

/** Every call the portal makes. It talks to this site only; the proxy adds the session. */
export function createApiClient({ fetch: send, clock, shown }: ClientTools) {
  async function call<Answer>(path: string, init: RequestInit): Promise<Answer> {
    const headers = new Headers(init.headers);
    if (shown) headers.set(EXPECTED_ORGANISATION, shown.id);
    const timeout = AbortSignal.timeout(TIMEOUT_MS);
    const signal = init.signal ? AbortSignal.any([init.signal, timeout]) : timeout;
    const answered = clock.asking?.();
    let response: Response;
    let bodyText: string;
    try {
      response = await send(`${BASE}${path}`, {
        ...init,
        headers,
        signal,
        credentials: "same-origin",
        cache: "no-store",
      });
      answered?.(response.headers);
      bodyText = await response.text();
    } catch {
      init.signal?.throwIfAborted();
      throw new ApiFailure(unreachable(), clock());
    }
    if (!response.ok) {
      const { status, headers } = response;
      const problem = readProblem({ status, bodyText, headers, now: clock() });
      if (problem.code === ORGANISATION_CHANGED) shown?.onChanged();
      throw new ApiFailure(problem, clock());
    }
    try {
      return JSON.parse(bodyText) as Answer;
    } catch {
      throw new ApiFailure(unreachable(), clock());
    }
  }

  /** Waits while another organisation is open, so a page never fills with the other one's rows. */
  const read = async <Answer>(
    path: string,
    signal: AbortSignal,
    query: Record<string, QueryValue> = {},
  ): Promise<Answer> => {
    const ask = () => call<Answer>(`${path}${queryString(query)}`, { method: "GET", signal });
    try {
      return await ask();
    } catch (error) {
      const isChanged = error instanceof ApiFailure && error.problem.code === ORGANISATION_CHANGED;
      if (!shown || !isChanged) throw error;
      await shown.whenBack(signal);
      return ask();
    }
  };

  const write = <Answer>(method: string, path: string, key: string, body: object = {}) =>
    call<Answer>(path, {
      method,
      headers: { "Content-Type": "application/json", "Idempotency-Key": key },
      body: JSON.stringify(body),
    });

  const id = encodeURIComponent;

  return {
    signInWithPassword: (
      body: SignIn.SignInWithPasswordSignInPasswordPost.RequestBody,
      key: string,
    ) => write<{ expires_at: string }>("POST", "/sign-in/password", key, body),
    signInWithCode: (body: SignIn.SignInWithCodeSignInCodePost.RequestBody, key: string) =>
      write<{ expires_at: string }>("POST", "/sign-in/code", key, body),
    requestCode: (body: SignIn.RequestSignInCodeSignInCodeRequestsPost.RequestBody, key: string) =>
      write<SignIn.RequestSignInCodeSignInCodeRequestsPost.ResponseBody>(
        "POST",
        "/sign-in/code-requests",
        key,
        body,
      ),
    session: (signal: AbortSignal) =>
      read<Session.ReadSessionSessionGet.ResponseBody>("/session", signal),
    switchOrganisation: (organisationId: string, key: string) =>
      write<Session.SwitchOrganisationSessionOrganisationPut.ResponseBody>(
        "PUT",
        "/session/organisation",
        key,
        { organisation_id: organisationId },
      ),
    signOut: (key: string) =>
      write<Session.SignOutSessionSignOutPost.ResponseBody>("POST", "/session/sign-out", key),
    signOutEverywhere: (key: string) =>
      write<Session.SignOutEverywhereSessionSignOutEverywherePost.ResponseBody>(
        "POST",
        "/session/sign-out-everywhere",
        key,
      ),
    setPasswordSignIn: (
      body: Account.SetPasswordSignInAccountPasswordSignInPut.RequestBody,
      key: string,
    ) =>
      write<Account.SetPasswordSignInAccountPasswordSignInPut.ResponseBody>(
        "PUT",
        "/account/password-sign-in",
        key,
        body,
      ),
    acceptInvitation: (invitationId: string, key: string) =>
      write<Invitations.AcceptInvitationInvitationsInvitationIdAcceptPost.ResponseBody>(
        "POST",
        `/invitations/${id(invitationId)}/accept`,
        key,
      ),
    declineInvitation: (invitationId: string, key: string) =>
      write<Invitations.DeclineInvitationInvitationsInvitationIdDeclinePost.ResponseBody>(
        "POST",
        `/invitations/${id(invitationId)}/decline`,
        key,
      ),

    parcels: (query: Parcels.ListParcelsParcelsGet.RequestQuery, signal: AbortSignal) =>
      read<Parcels.ListParcelsParcelsGet.ResponseBody>("/parcels", signal, { ...query }),
    parcel: (parcelId: string, signal: AbortSignal) =>
      read<Parcels.ReadParcelParcelsParcelIdGet.ResponseBody>(`/parcels/${id(parcelId)}`, signal),
    cancelParcel: (
      parcelId: string,
      body: Parcels.CancelParcelsParcelIdCancelPost.RequestBody,
      key: string,
    ) =>
      write<Parcels.CancelParcelsParcelIdCancelPost.ResponseBody>(
        "POST",
        `/parcels/${id(parcelId)}/cancel`,
        key,
        body,
      ),
    requestReturn: (
      parcelId: string,
      body: Parcels.AskForReturnParcelsParcelIdReturnPost.RequestBody,
      key: string,
    ) =>
      write<Parcels.AskForReturnParcelsParcelIdReturnPost.ResponseBody>(
        "POST",
        `/parcels/${id(parcelId)}/return`,
        key,
        body,
      ),
    bookParcel: (body: Parcels.BookParcelsPost.RequestBody, key: string) =>
      write<Parcels.BookParcelsPost.ResponseBody>("POST", "/parcels", key, body),

    makeBuyerLink: (parcelId: string, key: string) =>
      write<Parcels.MakeALinkForTheBuyerParcelsParcelIdBuyerLinksPost.ResponseBody>(
        "POST",
        `/parcels/${id(parcelId)}/buyer-links`,
        key,
      ),
    buyersReport: (parcelId: string, signal: AbortSignal) =>
      read<Answers["GET /parcels/{parcelId}/case"]>(`/parcels/${id(parcelId)}/case`, signal),
    buyersPhoto: (parcelId: string, photoId: string) =>
      call<Answers["GET /parcels/{parcelId}/case/photos/{photoId}"]>(
        `/parcels/${id(parcelId)}/case/photos/${id(photoId)}`,
        { method: "GET" },
      ),
    keepPlace: (parcelId: string, key: string) =>
      write<Parcels.KeepPlaceParcelsParcelIdPlacePost.ResponseBody>(
        "POST",
        `/parcels/${id(parcelId)}/place`,
        key,
      ),

    payments: (
      query: PayOnDelivery.ListPaymentsPayOnDeliveryGet.RequestQuery,
      signal: AbortSignal,
    ) =>
      read<PayOnDelivery.ListPaymentsPayOnDeliveryGet.ResponseBody>("/pay-on-delivery", signal, {
        ...query,
      }),
    confirmPayment: (
      parcelId: string,
      body: PayOnDelivery.ConfirmPayOnDeliveryParcelIdConfirmPost.RequestBody,
      key: string,
    ) =>
      write<PayOnDelivery.ConfirmPayOnDeliveryParcelIdConfirmPost.ResponseBody>(
        "POST",
        `/pay-on-delivery/${id(parcelId)}/confirm`,
        key,
        body,
      ),
    disputePayment: (
      parcelId: string,
      body: PayOnDelivery.DisputePayOnDeliveryParcelIdDisputePost.RequestBody,
      key: string,
    ) =>
      write<PayOnDelivery.DisputePayOnDeliveryParcelIdDisputePost.ResponseBody>(
        "POST",
        `/pay-on-delivery/${id(parcelId)}/dispute`,
        key,
        body,
      ),
    waivePayment: (
      parcelId: string,
      body: PayOnDelivery.WaivePayOnDeliveryParcelIdWaivePost.RequestBody,
      key: string,
    ) =>
      write<PayOnDelivery.WaivePayOnDeliveryParcelIdWaivePost.ResponseBody>(
        "POST",
        `/pay-on-delivery/${id(parcelId)}/waive`,
        key,
        body,
      ),
    till: (signal: AbortSignal) =>
      read<PayOnDelivery.ReadTillPayOnDeliveryTillGet.ResponseBody>(
        "/pay-on-delivery/till",
        signal,
      ),
    setTill: (body: PayOnDelivery.SetTillPayOnDeliveryTillPut.RequestBody, key: string) =>
      write<PayOnDelivery.SetTillPayOnDeliveryTillPut.ResponseBody>(
        "PUT",
        "/pay-on-delivery/till",
        key,
        body,
      ),

    areas: (signal: AbortSignal) => read<Areas.ListAreasAreasGet.ResponseBody>("/areas", signal),
    refusedGoods: (signal: AbortSignal) =>
      read<RefusedGoods.ReadRefusedGoodsRefusedGoodsGet.ResponseBody>("/refused-goods", signal),
    collectionAddress: (signal: AbortSignal) =>
      read<CollectionAddress.ReadCollectionAddressCollectionAddressGet.ResponseBody>(
        "/collection-address",
        signal,
      ),
    setCollectionAddress: (
      body: CollectionAddress.SetCollectionAddressCollectionAddressPut.RequestBody,
      key: string,
    ) =>
      write<CollectionAddress.SetCollectionAddressCollectionAddressPut.ResponseBody>(
        "PUT",
        "/collection-address",
        key,
        body,
      ),

    recipients: (query: Recipients.ListRecipientsRecipientsGet.RequestQuery, signal: AbortSignal) =>
      read<Recipients.ListRecipientsRecipientsGet.ResponseBody>("/recipients", signal, {
        ...query,
      }),
    registerSeller: (
      body: Organisations.RegisterSellerOrganisationsPost.RequestBody,
      key: string,
    ) =>
      write<Organisations.RegisterSellerOrganisationsPost.ResponseBody>(
        "POST",
        "/organisations",
        key,
        body,
      ),
    organisation: (organisationId: string, signal: AbortSignal) =>
      read<Organisations.ReadOrganisationOrganisationsOrganisationIdGet.ResponseBody>(
        `/organisations/${id(organisationId)}`,
        signal,
      ),
    changeOrganisation: (
      organisationId: string,
      body: Organisations.ChangeOrganisationOrganisationsOrganisationIdPatch.RequestBody,
      key: string,
    ) =>
      write<Organisations.ChangeOrganisationOrganisationsOrganisationIdPatch.ResponseBody>(
        "PATCH",
        `/organisations/${id(organisationId)}`,
        key,
        body,
      ),
    members: (
      organisationId: string,
      query: Organisations.ListMembersOrganisationsOrganisationIdMembersGet.RequestQuery,
      signal: AbortSignal,
    ) =>
      read<Organisations.ListMembersOrganisationsOrganisationIdMembersGet.ResponseBody>(
        `/organisations/${id(organisationId)}/members`,
        signal,
        { ...query },
      ),
    inviteMember: (
      organisationId: string,
      body: Organisations.InviteMemberOrganisationsOrganisationIdMembersPost.RequestBody,
      key: string,
    ) =>
      write<Organisations.InviteMemberOrganisationsOrganisationIdMembersPost.ResponseBody>(
        "POST",
        `/organisations/${id(organisationId)}/members`,
        key,
        body,
      ),
    changeMemberRole: (
      organisationId: string,
      memberId: string,
      body: Organisations.ChangeMemberRoleOrganisationsOrganisationIdMembersMemberIdRolePut.RequestBody,
      key: string,
    ) =>
      write<Organisations.ChangeMemberRoleOrganisationsOrganisationIdMembersMemberIdRolePut.ResponseBody>(
        "PUT",
        `/organisations/${id(organisationId)}/members/${id(memberId)}/role`,
        key,
        body,
      ),
    removeMember: (
      organisationId: string,
      memberId: string,
      body: Organisations.RemoveMemberOrganisationsOrganisationIdMembersMemberIdRemovePost.RequestBody,
      key: string,
    ) =>
      write<Organisations.RemoveMemberOrganisationsOrganisationIdMembersMemberIdRemovePost.ResponseBody>(
        "POST",
        `/organisations/${id(organisationId)}/members/${id(memberId)}/remove`,
        key,
        body,
      ),

    recipient: (recipientId: string, signal: AbortSignal) =>
      read<Recipients.ReadRecipientRecipientsRecipientIdGet.ResponseBody>(
        `/recipients/${id(recipientId)}`,
        signal,
      ),
    saveRecipient: (body: Recipients.SaveRecipientRecipientsPost.RequestBody, key: string) =>
      write<Recipients.SaveRecipientRecipientsPost.ResponseBody>("POST", "/recipients", key, body),
    changeRecipient: (
      recipientId: string,
      body: Recipients.EditRecipientRecipientsRecipientIdPatch.RequestBody,
      key: string,
    ) =>
      write<Recipients.EditRecipientRecipientsRecipientIdPatch.ResponseBody>(
        "PATCH",
        `/recipients/${id(recipientId)}`,
        key,
        body,
      ),
    enterAddress: (body: Addresses.EnterAddressAddressesPost.RequestBody, key: string) =>
      write<Addresses.EnterAddressAddressesPost.ResponseBody>("POST", "/addresses", key, body),
    destinations: (
      query: Destinations.ListDestinationsDestinationsGet.RequestQuery,
      signal: AbortSignal,
    ) =>
      read<Destinations.ListDestinationsDestinationsGet.ResponseBody>("/destinations", signal, {
        ...query,
      }),
    quote: (query: Quotes.ReadQuoteQuotesGet.RequestQuery, signal: AbortSignal) =>
      read<Quotes.ReadQuoteQuotesGet.ResponseBody>("/quotes", signal, { ...query }),
  };
}

export type ApiClient = ReturnType<typeof createApiClient>;
