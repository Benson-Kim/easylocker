"use client";

import { useState } from "react";

import { useMutation } from "../../lib/api/useMutation";
import { useClock, useNow } from "../../lib/clock/ClockProvider";
import {
  digitsOf,
  emptyValues,
  problemsIn,
  refusalIn,
  type SignInField,
  type SignInMethod,
  type SignInProblems,
  type SignInRefusal,
} from "./model";
import type { SignInPort } from "./port";

export interface SignInOptions {
  port: SignInPort;
  onSignedIn: () => void;
  online: boolean;
  startsWith?: SignInMethod;
}

export function useSignIn({ port, onSignedIn, online, startsWith = "password" }: SignInOptions) {
  const clock = useClock();
  const now = useNow();
  const [method, setMethod] = useState<SignInMethod>(startsWith);
  const [values, setValues] = useState(emptyValues);
  const [problems, setProblems] = useState<SignInProblems>({});
  /** Set once a code was asked for. Null while the person still has to give a phone number. */
  const [codeEndsAt, setCodeEndsAt] = useState<number | null>(null);
  /** Staff: the password was right, and a code is on its way to the phone we know. */
  const [isStaffCodeSent, setIsStaffCodeSent] = useState(false);
  const [isPasswordNeeded, setIsPasswordNeeded] = useState(false);
  const [isDone, setIsDone] = useState(false);

  const done = () => {
    setIsDone(true);
    setValues(emptyValues);
    onSignedIn();
  };
  const password = useMutation(port.withPassword, (answer) => {
    if (answer === "signedIn") return done();
    setIsStaffCodeSent(true);
    setValues((before) => ({ ...before, code: "" }));
  });
  const code = useMutation(port.withCode, (answer) => {
    if (answer === "signedIn") return done();
    startAgain("password");
    setIsPasswordNeeded(true);
  });
  const request = useMutation(port.requestCode, ({ validForSeconds }) => {
    setCodeEndsAt(clock() + validForSeconds * 1000);
    setValues((before) => ({ ...before, code: "" }));
    code.reset();
  });

  const isWaitingForCode = method === "phone" && codeEndsAt !== null;
  const step = method === "password" ? password : isWaitingForCode ? code : request;
  const isExpired = isWaitingForCode && now >= codeEndsAt;
  const refusal: SignInRefusal | null =
    refusalIn(step.state) ??
    (isWaitingForCode ? refusalIn(request.state) : null) ??
    (isExpired ? { kind: "expired" } : null) ??
    (isPasswordNeeded && step.state.kind === "idle" ? { kind: "passwordNeeded" } : null);

  const accept = (fields: readonly SignInField[]) => {
    const found = problemsIn(values, fields);
    setProblems(found);
    return Object.keys(found).length === 0;
  };
  const resetAll = () => {
    setProblems({});
    password.reset();
    code.reset();
    request.reset();
  };

  const startAgain = (next: SignInMethod) => {
    resetAll();
    setCodeEndsAt(null);
    setIsStaffCodeSent(false);
    setIsPasswordNeeded(false);
    setValues((before) => ({ ...before, code: "" }));
    setMethod(next);
  };
  const sendPassword = (fields: readonly SignInField[]) => {
    if (!accept(fields)) return;
    const email = values.email.trim();
    void password.run({
      email,
      password: values.password,
      ...(fields.includes("code") ? { code: digitsOf(values.code) } : {}),
    });
  };

  return {
    online,
    method,
    /** What the person typed last, and so what a refusal is about. */
    proof: isStaffCodeSent ? ("phone" as const) : method,
    isStaffCodeSent,
    values,
    problems: refusal?.kind === "field" ? serverProblem(refusal.field, problems) : problems,
    refusal,
    isWaitingForCode,
    isBusy: isDone || [password, code, request].some(({ state }) => state.kind === "running"),
    change: (field: SignInField, value: string) => {
      setValues((before) => ({ ...before, [field]: value }));
      setProblems((before) =>
        Object.fromEntries(Object.entries(before).filter(([name]) => name !== field)),
      );
    },
    choose: startAgain,
    askForStaffCode: () => sendPassword(["email", "password"]),
    changePhone: () => {
      resetAll();
      setCodeEndsAt(null);
    },
    askForCode: () => {
      if (accept(["phone"])) void request.run(values.phone.trim());
    },
    submit: () => {
      if (method === "password") {
        sendPassword(isStaffCodeSent ? ["email", "password", "code"] : ["email", "password"]);
      } else if (!isWaitingForCode) {
        if (accept(["phone"])) void request.run(values.phone.trim());
      } else if (accept(["code"])) {
        void code.run({ phone: values.phone.trim(), code: digitsOf(values.code) });
      }
    },
  };
}

function serverProblem(field: SignInField, problems: SignInProblems): SignInProblems {
  return { ...problems, [field]: `signIn.problem.${field}` };
}

export type SignInWorkflow = ReturnType<typeof useSignIn>;
