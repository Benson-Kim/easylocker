"use client";

import { SignInView } from "./SignInView";
import { type SignInOptions, useSignIn } from "./useSignIn";

/** `isTextKept` when the session ended while something was being typed. */
export function SignIn({ isTextKept, ...options }: SignInOptions & { isTextKept?: boolean }) {
  return <SignInView {...useSignIn(options)} {...(isTextKept ? { isTextKept } : {})} />;
}
