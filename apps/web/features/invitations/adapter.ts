import type { ApiClient } from "../../lib/api/client";
import type { InvitationsPort } from "./port";

export function invitationsAdapter({ write }: Pick<ApiClient, "write">): InvitationsPort {
  return {
    answer: ({ invitationId, accepts }, key) =>
      write(
        "POST",
        `/invitations/${encodeURIComponent(invitationId)}/${accepts ? "accept" : "decline"}`,
        key,
      ),
    setPassword: ({ email, password }, key) =>
      write("PUT", "/account/password-sign-in", key, { email, new_password: password }),
  };
}
