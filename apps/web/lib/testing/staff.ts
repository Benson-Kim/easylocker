import "../i18n/staff";

import { createElement, type ReactElement } from "react";
import { vi } from "vitest";

import { StaffProvider } from "../../components/staff/StaffContext";
import { samplePermissions } from "../../features/demo/samplePermissions";
import type { RoleKey } from "../navigation/roles";
import { pageElement } from "./page";

export const ME = "10000000-0000-4000-8000-000000000001";
export const COLLEAGUE = "20000000-0000-4000-8000-000000000002";

export interface StaffTesting {
  role?: RoleKey;
  without?: readonly string[];
  online?: boolean;
}

export const onRightsLost = vi.fn();

/** A staff page as one of our own people sees it. */
export function staffElement(page: ReactElement, options: StaffTesting = {}): ReactElement {
  const { role = "support", without = [], online = true } = options;
  const permissions = samplePermissions[role].filter((one) => !without.includes(one));
  const value = { personId: ME, permissions, online, onRightsLost };
  return pageElement(createElement(StaffProvider, { value, children: page }));
}
