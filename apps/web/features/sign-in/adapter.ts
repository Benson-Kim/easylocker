import type { ApiClient } from "../../lib/api/client";
import type { SignInPort } from "./port";

export function signInAdapter(api: ApiClient): SignInPort {
  return {
    withPassword: (input, key) => api.signInWithPassword(input, key),
    requestCode: async (phone, key) => {
      const { valid_for_seconds } = await api.requestCode({ phone }, key);
      return { validForSeconds: valid_for_seconds };
    },
    withCode: (input, key) => api.signInWithCode(input, key),
  };
}
