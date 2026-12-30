"use client";

import { PASSWORD_PATH, pages } from "../../lib/navigation/entries";
import { signInHref } from "../../lib/navigation/returnPath";
import { PasswordForm } from "../account/PasswordForm";
import { useWorkspace } from "./WorkspaceContext";

export function PasswordPage() {
  const { account, online } = useWorkspace();
  return (
    <PasswordForm
      port={account}
      online={online}
      signInHref={signInHref(PASSWORD_PATH)}
      signInAfterHref={signInHref(pages.account.path)}
    />
  );
}
