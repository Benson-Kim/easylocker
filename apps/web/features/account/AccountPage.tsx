"use client";

import type { ReactNode } from "react";

import { AccountView } from "./AccountView";
import { type AccountOptions, useAccount } from "./useAccount";

/** `invitations` belong to the session, which has a feature of its own. */
export function AccountPage({
  invitations,
  ...options
}: AccountOptions & { invitations: ReactNode }) {
  return <AccountView {...useAccount(options)} invitations={invitations} />;
}
