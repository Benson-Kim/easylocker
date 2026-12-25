"use client";

import { useRouter } from "next/navigation";
import { useMemo } from "react";

import { useResolveHref } from "../../../components/RouteLink";
import { emptyForm, type SellerForm, type Step } from "../../registration/model";
import type { Registration, RegistrationPort } from "../../registration/port";
import { Register } from "../../registration/Register";
import { noAnswer, refusal } from "../outcomes";
import { DEMO_NOW } from "../sampleData";
import { usePressed } from "../usePressed";
import { demoScreen, type DemoScreenProps } from "./types";

const states = {
  ready: { label: "demo.state.ready" },
  individual: { label: "demo.state.individual" },
  business: { label: "demo.state.business" },
  fieldErrors: { label: "demo.state.fieldErrors" },
  documents: { label: "demo.state.documents" },
  unknown: { label: "demo.state.unknown" },
  error: { label: "demo.state.error" },
  tooMany: { label: "demo.state.tooMany" },
  offline: { label: "demo.state.offline", sync: "offlineEmpty" },
} as const;
type State = keyof typeof states;

const grace: SellerForm = { ...emptyForm, name: "Grace Njeri", phone: "0700 000 401" };
const fabrics: SellerForm = {
  ...grace,
  legalType: "business",
  name: "Njeri Fabrics Limited",
  email: "grace@example.com",
  address: "River Road, Nairobi",
};

const starts: Partial<Record<State, { form: SellerForm; step: Step }>> = {
  individual: { form: grace, step: "details" },
  business: { form: fabrics, step: "details" },
  fieldErrors: { form: { ...fabrics, name: "", phone: "0700" }, step: "details" },
  documents: { form: grace, step: "documents" },
  unknown: { form: grace, step: "details" },
  error: { form: grace, step: "details" },
  tooMany: { form: grace, step: "details" },
  offline: { form: grace, step: "details" },
};
const PRESSED: readonly State[] = ["fieldErrors", "unknown", "error", "tooMany"];

const registered: Registration = {
  asOf: DEMO_NOW,
  name: grace.name,
  phone: grace.phone,
  legalType: "individual",
  status: "pending",
  documents: null,
  reason: null,
};

function samplePort(state: State): RegistrationPort {
  return {
    register: () => {
      if (state === "unknown") return Promise.reject(noAnswer());
      if (state === "error") return Promise.reject(refusal(422, "validation_failed"));
      if (state === "tooMany") {
        const retryAt = DEMO_NOW + 60 * 60_000;
        return Promise.reject(refusal(429, "too_many_requests", { retryAt }));
      }
      return Promise.resolve({ organisationId: "sample" });
    },
    read: () => Promise.resolve(registered),
    ...(state === "documents" ? { sendDocument: () => Promise.resolve({}) } : {}),
  };
}

function Screen({ state, online }: DemoScreenProps<State>) {
  const router = useRouter();
  const resolve = useResolveHref();
  const port = useMemo(() => samplePort(state), [state]);
  usePressed(PRESSED.includes(state));
  const start = starts[state];
  return (
    <Register
      port={port}
      online={online}
      onRegistered={() => router.push(resolve("/registration"))}
      onLeave={() => router.push(resolve("/sign-in"))}
      {...(start ? { startsWith: start.form, startsAt: start.step } : {})}
    />
  );
}

export const registrationScreen = demoScreen({
  label: "demo.screen.B1",
  menuPage: "home",
  isPublic: true,
  states,
  Screen,
});
