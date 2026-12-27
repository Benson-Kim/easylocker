import type {
  FeePayment,
  FeePaymentPort,
  Method,
  MethodKind,
  Offer,
  Purpose,
} from "../fee-payment/port";
import { DEMO_NOW, kes } from "./sampleData";

const MINUTE = 60_000;
export const REFERENCE = "NF 4821 0937";

const payTo = { number: "000000", reference: REFERENCE };
const account = {
  number: "0000 000 000",
  reference: REFERENCE,
  name: "Mfano Parcels",
  bank: "Mfano Bank, Mfano branch",
};

export const sampleMethods: readonly Method[] = [
  { kind: "mpesa", most: kes(250_000), takesPrompt: true, payTo },
  { kind: "airtel", most: kes(250_000), takesPrompt: true, payTo },
  { kind: "bank", most: null, account },
];

export const feesDue: Purpose = { kind: "due" };

const phones = { mpesa: "+254700000401", airtel: "+254730000401", bank: null } as const;

export function samplePayment(method: MethodKind, more: Partial<FeePayment> = {}): FeePayment {
  const way = more.way ?? (method === "bank" ? "typed" : "prompt");
  return {
    id: "sample-payment",
    method,
    way,
    status: "PENDING",
    asOf: DEMO_NOW,
    startedAt: DEMO_NOW - (way === "prompt" ? 2 : 67) * MINUTE,
    endedAt: null,
    amount: kes(1_500),
    received: null,
    payerPhone: way === "prompt" ? phones[method] : null,
    payTo: method === "bank" ? null : payTo,
    account: method === "bank" ? account : null,
    reference: REFERENCE,
    receipt: null,
    reason: null,
    ...more,
  };
}

export function sampleOffer(purpose: Purpose, more: Partial<Offer> = {}): Offer {
  const total = purpose.kind === "topUp" ? purpose.amount : kes(1_500);
  return {
    asOf: DEMO_NOW,
    lines: [
      purpose.kind === "topUp"
        ? { kind: "topUp", amount: total }
        : { kind: "fees", parcels: 6, amount: total },
    ],
    total,
    methods: sampleMethods,
    payerPhone: phones.mpesa,
    unfinished: null,
    ...more,
  };
}

const checking = samplePayment("mpesa", {
  status: "UNKNOWN",
  startedAt: DEMO_NOW - 10 * MINUTE,
  asOf: DEMO_NOW - MINUTE,
});

/** A payment nobody has an answer about yet. */
export const checkingPayment: FeePaymentPort = {
  offer: (purpose) => Promise.resolve(sampleOffer(purpose, { unfinished: checking })),
  start: () => Promise.resolve(checking),
  read: () => Promise.resolve({ ...checking, asOf: DEMO_NOW }),
};
