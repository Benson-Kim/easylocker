"use client";

import type { Permission } from "@easylocker/contracts";
import { createContext, type ReactNode, useContext, useMemo } from "react";

export interface Staff {
  personId: string;
  permissions: readonly string[];
  online: boolean;
  /** Asks the server again what this person may do, after it refused something the page offered. */
  onRightsLost: () => void;
  onLoaded?: ((asOf: number) => void) | undefined;
}

const StaffContext = createContext<Staff | null>(null);

export function StaffProvider({ value, children }: { value: Staff; children: ReactNode }) {
  return <StaffContext value={value}>{children}</StaffContext>;
}

/** Who is working here and what the server lets them do. It hides steps; it never allows one. */
export function useStaff() {
  const staff = useContext(StaffContext);
  if (!staff) throw new Error("useStaff needs a StaffProvider");
  return useMemo(
    () => ({
      ...staff,
      may: (permission: Permission) => staff.permissions.includes(permission),
      /** The server names people by id only. */
      isMe: (personId: string | null) => personId === staff.personId,
    }),
    [staff],
  );
}
