"use client";

import { RegisterView } from "./RegisterView";
import { type RegisterOptions, useRegister } from "./useRegister";

export interface RegisterProps extends RegisterOptions {
  onLeave: () => void;
  privacyHref?: string | null;
}

export function Register({ onLeave, privacyHref = null, ...options }: RegisterProps) {
  return <RegisterView {...useRegister(options)} onLeave={onLeave} privacyHref={privacyHref} />;
}
