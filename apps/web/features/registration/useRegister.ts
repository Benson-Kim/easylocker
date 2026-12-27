"use client";

import { useState } from "react";

import { useMutation } from "../../lib/api/useMutation";
import { useStepBack } from "../../lib/useStepBack";
import {
  documentsFor,
  emptyForm,
  newSeller,
  problemsIn,
  registerProblem,
  type SellerField,
  type SellerForm,
  type SellerProblems,
  type Step,
  stepsOf,
} from "./model";
import type { LegalType, RegistrationPort } from "./port";
import { useDocuments } from "./useDocuments";

export interface RegisterOptions {
  port: RegistrationPort;
  online: boolean;
  onRegistered: (organisationId: string) => void;
  startsWith?: SellerForm;
  startsAt?: Step;
}

export function useRegister(options: RegisterOptions) {
  const { port, online, onRegistered, startsWith = emptyForm, startsAt = "type" } = options;
  const [form, setForm] = useState(startsWith);
  const [step, setStep] = useState<Step>(startsAt);
  const [problems, setProblems] = useState<SellerProblems>({});
  const [corrections, setCorrections] = useState(0);
  /** Set once the server has the seller. From then on only documents are sent. */
  const [organisationId, setOrganisationId] = useState<string | null>(null);

  const documents = useDocuments(port.sendDocument, () => undefined);
  const steps = stepsOf(documents.canSend);
  const kinds = documentsFor(form.legalType);

  const finish = async (id: string) => {
    if (!documents.canSend || (await documents.send(id))) onRegistered(id);
  };
  const register = useMutation(port.register, ({ organisationId: id }) => {
    setOrganisationId(id);
    void finish(id);
  });
  const problem = registerProblem(register.state);
  if (problem?.kind === "field" && step !== "details") setStep("details");

  const submit = () => {
    if (organisationId) void finish(organisationId);
    else void register.run(newSeller(form));
  };
  const isUnknown = problem?.kind === "unknown";
  const at = steps.indexOf(step);
  /** Null on the first step, and once the details can no longer be changed here. */
  const back =
    at > 0 && organisationId === null && !isUnknown ? () => setStep(steps[at - 1] ?? "type") : null;
  useStepBack(at, () => back?.());
  return {
    form,
    step,
    steps,
    position: at + 1,
    online,
    problems: {
      ...problems,
      ...(problem?.kind === "field" ? { [problem.field]: problem.message } : {}),
    } satisfies SellerProblems,
    problem,
    corrections,
    documents,
    kinds,
    isLast: at === steps.length - 1,
    isComplete: step !== "documents" || kinds.every((kind) => documents.chosen[kind]),
    isRegistered: organisationId !== null,
    /** Changed details would register a second seller, in case the first one was taken. */
    isFixed: register.state.kind === "running" || isUnknown || organisationId !== null,
    isBusy: register.state.kind === "running" || documents.isSending,
    chooseType: (legalType: LegalType) => {
      setForm((before) => ({ ...before, legalType }));
      setProblems({});
    },
    change: (field: SellerField, value: string) => {
      setForm((before) => ({ ...before, [field]: value }));
      setProblems((before) =>
        Object.fromEntries(Object.entries(before).filter(([name]) => name !== field)),
      );
      if (problem?.kind === "field") register.reset();
    },
    back,
    next: () => {
      if (step === "details") {
        const found = problemsIn(form);
        setProblems(found);
        if (Object.keys(found).length > 0) return setCorrections((count) => count + 1);
      }
      const following = steps[at + 1];
      if (isUnknown) void register.again();
      else if (following) setStep(following);
      else submit();
    },
  };
}

export type RegisterWorkflow = ReturnType<typeof useRegister>;
