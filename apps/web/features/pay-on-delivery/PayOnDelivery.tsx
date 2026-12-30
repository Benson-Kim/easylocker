"use client";

import { PayOnDeliveryView } from "./PayOnDeliveryView";
import { type PayOnDeliveryOptions, usePayOnDelivery } from "./usePayOnDelivery";

export function PayOnDelivery(options: PayOnDeliveryOptions) {
  return <PayOnDeliveryView {...usePayOnDelivery(options)} />;
}
