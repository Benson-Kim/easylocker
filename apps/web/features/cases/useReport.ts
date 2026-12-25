"use client";

import { useCallback, useState } from "react";

import { useMutation } from "../../lib/api/useMutation";
import { useLoad } from "../../lib/useLoad";
import { writeTrouble } from "./model";
import type { CaseParcel, CasesPort, CaseSummary, Photo, ProblemKind } from "./port";

export type ReportStep = "parcel" | "kind" | "details";

export interface ReportOptions {
  port: CasesPort;
  online: boolean;
  /** The parcel the person came from. Null to choose one here. */
  parcel: CaseParcel | null;
  startsWith?: { step: ReportStep; kind: ProblemKind; message: string };
}

export function useReport({ port, online, parcel: given, startsWith }: ReportOptions) {
  const first: ReportStep = given ? "kind" : "parcel";
  const [step, setStep] = useState<ReportStep>(startsWith?.step ?? first);
  const [parcel, setParcel] = useState<CaseParcel | null>(given);
  const [kind, setKind] = useState<ProblemKind | null>(startsWith?.kind ?? null);
  const [message, setMessage] = useState(startsWith?.message ?? "");
  const [photos, setPhotos] = useState<readonly Photo[]>([]);
  const [typed, setTyped] = useState("");
  const [search, setSearch] = useState("");
  const [isIncomplete, setIsIncomplete] = useState(false);
  const [sent, setSent] = useState<CaseSummary | null>(null);

  const find = useCallback(
    (signal: AbortSignal) => (given ? Promise.resolve([]) : port.parcels(search, signal)),
    [port, given, search],
  );
  const parcels = useLoad(find);
  const report = useMutation(port.report, setSent);

  const steps: readonly ReportStep[] = given ? ["kind", "details"] : ["parcel", "kind", "details"];
  const at = steps.indexOf(step);
  const isAnswered = { parcel, kind, details: message.trim() }[step];
  return {
    step,
    position: at + 1,
    total: steps.length,
    online,
    parcel,
    parcels,
    typed,
    setTyped,
    find: () => setSearch(typed.trim()),
    pick: (one: CaseParcel) => {
      setParcel(one);
      setIsIncomplete(false);
    },
    kind,
    chooseKind: (next: ProblemKind) => {
      setKind(next);
      setIsIncomplete(false);
    },
    message,
    write: (next: string) => {
      setMessage(next);
      setIsIncomplete(false);
    },
    photos,
    setPhotos,
    isIncomplete,
    sent,
    isBusy: report.state.kind === "running",
    trouble: writeTrouble(report.state),
    back: at > 0 ? () => setStep(steps[at - 1] ?? first) : null,
    next: () => {
      if (!isAnswered) return setIsIncomplete(true);
      const following = steps[at + 1];
      if (following) return setStep(following);
      if (!parcel || !kind) return setStep(first);
      void report.run({ parcelId: parcel.id, kind, message: message.trim(), photos });
    },
  };
}

export type ReportWorkflow = ReturnType<typeof useReport>;
