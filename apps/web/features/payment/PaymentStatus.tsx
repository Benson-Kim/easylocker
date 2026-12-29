"use client";

import { PaymentStatusView } from "./PaymentStatusView";
import type { PaymentSnapshot, PaymentStatusPort } from "./port";
import { usePaymentStatus } from "./usePaymentStatus";

export function PaymentStatus({
  port,
  initial,
}: {
  port: PaymentStatusPort;
  initial: PaymentSnapshot;
}) {
  return <PaymentStatusView {...usePaymentStatus(port, initial)} />;
}
