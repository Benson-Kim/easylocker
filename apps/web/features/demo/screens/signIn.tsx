"use client";

import { useMemo, useState } from "react";

import { SignIn } from "../../sign-in/SignIn";
import type { SignInPort } from "../../sign-in/port";
import { DemoSignedOut } from "../DemoSignedOut";
import { never, refusal } from "../outcomes";
import { DEMO_NOW } from "../sampleData";
import { type DemoStep, useSteps } from "../usePressed";
import { demoScreen, type DemoScreenProps } from "./types";

const states = {
  ready: { label: "demo.state.ready" },
  password: { label: "demo.state.password" },
  code: { label: "demo.state.code" },
  codeWrong: { label: "demo.state.codeWrong" },
  staffCode: { label: "demo.state.staffCode" },
  wrong: { label: "demo.state.wrong" },
  tooMany: { label: "demo.state.tooMany" },
  loading: { label: "demo.state.loading" },
  error: { label: "demo.state.error" },
  offline: { label: "demo.state.offline", sync: "offlineEmpty" },
} as const;
type State = keyof typeof states;

const EMAIL = { email: "grace@example.com", password: "sample" };
const PHONE = { phone: "0700 000 401" };
const nothing: readonly DemoStep[] = [];
const steps: Partial<Record<State, readonly DemoStep[]>> = {
  code: [PHONE],
  codeWrong: [PHONE, { code: "482913" }],
  staffCode: [EMAIL],
  wrong: [EMAIL],
  tooMany: [EMAIL],
  loading: [EMAIL],
  error: [EMAIL],
};

function samplePort(state: State): SignInPort {
  const password = () => {
    switch (state) {
      case "loading":
        return never;
      case "wrong":
        return Promise.reject(refusal(401, "wrong_credentials"));
      case "tooMany":
        return Promise.reject(
          refusal(429, "too_many_attempts", { retryAt: DEMO_NOW + 30 * 60_000 }),
        );
      case "error":
        return Promise.reject(refusal(503, "unavailable"));
      case "staffCode":
        return Promise.resolve("codeNeeded" as const);
      default:
        return Promise.resolve("signedIn" as const);
    }
  };
  return {
    withPassword: password,
    requestCode: () => Promise.resolve({ validForSeconds: 300 }),
    withCode: () =>
      state === "codeWrong"
        ? Promise.reject(refusal(401, "wrong_credentials"))
        : Promise.resolve("signedIn"),
  };
}

function Screen({ state, online }: DemoScreenProps<State>) {
  const port = useMemo(() => samplePort(state), [state]);
  const [isDone, setIsDone] = useState(false);
  useSteps(steps[state] ?? nothing);
  if (isDone) return <DemoSignedOut again="/demo" />;
  return (
    <SignIn
      port={port}
      online={online}
      startsWith={state === "ready" || state.startsWith("code") ? "phone" : "password"}
      onSignedIn={() => setIsDone(true)}
    />
  );
}

export const signInScreen = demoScreen({
  label: "demo.screen.A1",
  menuPage: "parcels",
  isPublic: true,
  states,
  Screen,
});
