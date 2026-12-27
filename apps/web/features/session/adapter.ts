import type { ApiClient } from "../../lib/api/client";
import { DEFAULT_TIME_ZONE } from "../../lib/format/defaults";
import type { SessionPort, SignedInSession } from "./port";

type SessionDto = Awaited<ReturnType<ApiClient["session"]>>;

/** The answer lists permissions for the active organisation only. */
export function signedInSession(answer: SessionDto): SignedInSession {
  const current = answer.active_organisation_id;
  return {
    personId: answer.person.id,
    personName: answer.person.full_name,
    organisations: answer.organisations.map(({ id, name, roles, status }) => ({
      id,
      name,
      roles,
      status,
      permissions: id === current ? answer.permissions : [],
      timeZone: DEFAULT_TIME_ZONE,
    })),
    currentOrganisationId: answer.organisations.some(({ id }) => id === current) ? current : null,
    invitations: answer.invitations.map((one) => ({
      id: one.id,
      organisationId: one.organisation_id,
      organisationName: one.organisation_name,
      role: one.role,
    })),
    asOf: Date.parse(answer.as_of),
  };
}

export function sessionAdapter(api: ApiClient): SessionPort {
  return {
    load: async (signal) => signedInSession(await api.session(signal)),
    switchOrganisation: async (organisationId, key) =>
      signedInSession(await api.switchOrganisation(organisationId, key)),
    signOut: (key) => api.signOut(key),
    answerInvitation: ({ invitation, accepts }, key) =>
      accepts
        ? api.acceptInvitation(invitation.id, key)
        : api.declineInvitation(invitation.id, key),
  };
}
