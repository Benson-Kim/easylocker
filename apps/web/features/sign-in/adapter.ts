import type { ProblemCode } from "../../lib/api/problem";
import type { ApiClient } from "../../lib/api/client";
import { ApiFailure } from "../../lib/api/failure";
import type { SignInPort } from "./port";

/** The server says "one more thing" as a refusal. Here it is the next step, not a mistake. */
async function signedInUnless<Next>(call: Promise<unknown>, code: ProblemCode, next: Next) {
  try {
    await call;
    return "signedIn" as const;
  } catch (error) {
    if (error instanceof ApiFailure && error.isRefusal && error.problem.code === code) return next;
    throw error;
  }
}

export function signInAdapter(api: ApiClient): SignInPort {
  return {
    withPassword: (input, key) =>
      signedInUnless(api.signInWithPassword(input, key), "code_needed", "codeNeeded" as const),
    requestCode: async (phone, key) => {
      const { valid_for_seconds } = await api.requestCode({ phone }, key);
      return { validForSeconds: valid_for_seconds };
    },
    withCode: (input, key) =>
      signedInUnless(api.signInWithCode(input, key), "password_needed", "passwordNeeded" as const),
  };
}
