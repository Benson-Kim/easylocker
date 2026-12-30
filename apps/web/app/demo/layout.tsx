import { notFound } from "next/navigation";
import type { ReactNode } from "react";

import { isDemoEnabled } from "../../lib/demoAccess";

export default function DemoLayout({ children }: { children: ReactNode }) {
  if (!isDemoEnabled(process.env)) notFound();
  return children;
}
