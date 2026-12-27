import type { ReactNode } from "react";

import { AwayPage } from "../../features/away/AwayPage";
import { isAwayPageWanted } from "../../features/away/wanted";
import { Portal } from "../../features/portal/Portal";

export default function PortalLayout({ children }: { children: ReactNode }) {
  return (
    <>
      <AwayPage isWanted={isAwayPageWanted(process.env)} />
      <Portal>{children}</Portal>
    </>
  );
}
