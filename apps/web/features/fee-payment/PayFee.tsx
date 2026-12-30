"use client";

import { PayFeeView } from "./PayFeeView";
import { type PayFeeOptions, usePayFee } from "./usePayFee";

export function PayFee({ port, purpose, online, ...rest }: PayFeeOptions) {
  return <PayFeeView {...usePayFee({ port, purpose, online, ...rest })} port={port} />;
}
