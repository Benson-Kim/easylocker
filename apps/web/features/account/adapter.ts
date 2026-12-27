import type { ApiClient } from "../../lib/api/client";
import { ApiFailure } from "../../lib/api/failure";
import type { AccountPort } from "./port";

const UNVERSIONED = 0;

/** An answer that nobody is signed in is what signing out everywhere asked for. */
async function orAlreadyOut(ending: Promise<unknown>): Promise<unknown> {
  try {
    return await ending;
  } catch (error) {
    if (error instanceof ApiFailure && error.problem.status === 401) return null;
    throw error;
  }
}

export function accountAdapter(api: ApiClient): AccountPort {
  return {
    read: async (signal) => {
      const { as_of, expires_at, person } = await api.session(signal);
      return {
        asOf: Date.parse(as_of),
        version: UNVERSIONED,
        name: person.full_name,
        phone: person.phone,
        email: person.email,
        hasPassword: person.has_password,
        passwordChangedAt: null,
        signedInUntil: Date.parse(expires_at),
      };
    },
    setPassword: ({ email, current, next }, key) =>
      api.setPasswordSignIn({ email, new_password: next, current_password: current }, key),
    signOutEverywhere: (_, key) => orAlreadyOut(api.signOutEverywhere(key)),
  };
}
