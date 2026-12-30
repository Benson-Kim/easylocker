import type { ReactNode } from "react";

import { AwayPage } from "../../features/away/AwayPage";
import { isAwayPageWanted } from "../../features/away/wanted";
import { privacyHref } from "../../features/privacy/open";
import { Portal } from "../../features/portal/Portal";

export default function PortalLayout({ children }: { children: ReactNode }) {
  return (
    <>
      <AwayPage isWanted={isAwayPageWanted(process.env)} />
      <Portal privacyHref={privacyHref(process.env)}>{children}</Portal>
    </>
  );
}
