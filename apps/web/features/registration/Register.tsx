"use client";

import { RegisterView } from "./RegisterView";
import { type RegisterOptions, useRegister } from "./useRegister";

export interface RegisterProps extends RegisterOptions {
  onLeave: () => void;
}

export function Register({ onLeave, ...options }: RegisterProps) {
  return <RegisterView {...useRegister(options)} onLeave={onLeave} />;
}
