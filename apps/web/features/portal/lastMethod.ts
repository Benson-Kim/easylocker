import type { LastMethod } from "../sign-in/useSignIn";

const KEY = "sign-in-method:1";

/** Which way someone signed in last, and nothing about who. A browser that keeps nothing asks. */
export const deviceLastMethod: LastMethod = {
  read: () => {
    try {
      const kept = window.localStorage.getItem(KEY);
      return kept === "phone" || kept === "password" ? kept : null;
    } catch {
      return null;
    }
  },
  write: (method) => {
    try {
      window.localStorage.setItem(KEY, method);
    } catch {
      // Phone and code comes first again next time.
    }
  },
};
