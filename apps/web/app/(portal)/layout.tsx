import type { ReactNode } from "react";

import { Portal } from "../../features/portal/Portal";

export default function PortalLayout({ children }: { children: ReactNode }) {
  return <Portal>{children}</Portal>;
}
