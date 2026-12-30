"use client";

import { PasswordFormView } from "./PasswordFormView";
import { type PasswordFormOptions, usePasswordForm } from "./usePasswordForm";

export function PasswordForm(options: PasswordFormOptions) {
  return <PasswordFormView {...usePasswordForm(options)} />;
}
