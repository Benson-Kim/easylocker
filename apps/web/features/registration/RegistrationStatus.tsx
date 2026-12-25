"use client";

import { RegistrationStatusView } from "./RegistrationStatusView";
import { type RegistrationStatusOptions, useRegistrationStatus } from "./useRegistrationStatus";

export function RegistrationStatus(options: RegistrationStatusOptions) {
  return <RegistrationStatusView {...useRegistrationStatus(options)} />;
}
