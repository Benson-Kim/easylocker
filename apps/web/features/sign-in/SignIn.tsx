"use client";

import { SignInView } from "./SignInView";
import { type SignInOptions, useSignIn } from "./useSignIn";

export function SignIn(props: SignInOptions) {
  return <SignInView {...useSignIn(props)} />;
}
