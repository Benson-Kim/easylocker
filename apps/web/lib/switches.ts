/**
 * What the signed-in pages leave out until the server can do it. Each stays off until the API
 * supports the whole of it, because an offer that ends nowhere costs a seller a parcel.
 */
export const switches = {
  /** Needs a way to confirm or waive the payment before the parcel is handed over. */
  payOnDelivery: false,
  /** Needs refunds that run. Even then the server says, for each parcel, that one will be made. */
  refundPromise: false,
} as const satisfies Record<string, boolean>;
