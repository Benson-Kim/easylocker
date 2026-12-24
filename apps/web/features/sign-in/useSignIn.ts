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
}

export function useSignIn({ port, onSignedIn }: SignInOptions) {
  const clock = useClock();
  const now = useNow();
  const [method, setMethod] = useState<SignInMethod>("password");
  const [values, setValues] = useState(emptyValues);
  const [problems, setProblems] = useState<SignInProblems>({});
  /** Set once a code was asked for. Null while the person still has to give a phone number. */
  const [codeEndsAt, setCodeEndsAt] = useState<number | null>(null);
  const [isDone, setIsDone] = useState(false);

  const done = () => {
    setIsDone(true);
    setValues(emptyValues);
    onSignedIn();
  };
  const password = useMutation(port.withPassword, done);
  const code = useMutation(port.withCode, done);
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
    (isExpired ? { kind: "expired" } : null);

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

  return {
    method,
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
    choose: (next: SignInMethod) => {
      resetAll();
      setCodeEndsAt(null);
      setMethod(next);
    },
    changePhone: () => {
      resetAll();
      setCodeEndsAt(null);
    },
    askForCode: () => {
      if (accept(["phone"])) void request.run(values.phone.trim());
    },
    submit: () => {
      if (method === "password") {
        const { email, password: secret } = values;
        if (accept(["email", "password"])) {
          void password.run({ email: email.trim(), password: secret });
        }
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
