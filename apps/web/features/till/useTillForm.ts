"use client";

import { useEffect, useState } from "react";

import { useMutation } from "../../lib/api/useMutation";
import { useLoad } from "../../lib/useLoad";
import { isForTheQuestion, tillTrouble } from "./model";
import type { Till, TillPort } from "./port";

export interface TillFormOptions {
  port: TillPort;
  online: boolean;
  organisationName: string;
  /** Leads to sign-in and back to this page. */
  signInHref: string;
  /** Null while this organisation cannot book. */
  bookHref: string | null;
  startsWith?: string;
  startsAsking?: boolean;
}

/**
 * What is typed here lives in this page only. It is never put in the address, in storage or in a
 * log, so after signing in again it has to be typed again.
 */
export function useTillForm(options: TillFormOptions) {
  const { port, online, organisationName, signInHref, bookHref } = options;
  const { startsWith = "", startsAsking = false } = options;
  const { state, reload } = useLoad(port.read);
  const [typed, setTyped] = useState(startsWith);
  const [isAsking, setIsAsking] = useState(startsAsking);
  const [isEmpty, setIsEmpty] = useState(false);
  /** Counts the times the field was left empty, so the page can go to it each time. */
  const [corrections, setCorrections] = useState(0);
  const [saved, setSaved] = useState<Till | null>(null);
  const save = useMutation(port.set, (till) => {
    setIsAsking(false);
    setSaved(till);
  });

  const trouble = tillTrouble(save.state);
  const failed = save.state.kind === "failed" ? save.state.failure.problem : null;
  const read = state.kind === "ready" ? state.value : null;
  const [newer, setNewer] = useState<Till | null>(null);
  const theirs = trouble?.kind === "changed" && failed ? port.inClash(failed) : null;
  if (theirs && theirs.version !== newer?.version) setNewer(theirs);
  const current = newer && read && newer.version > read.version ? newer : read;

  const isStaleWithoutCopy = trouble?.kind === "changed" && !theirs;
  useEffect(() => {
    if (isStaleWithoutCopy) reload();
  }, [isStaleWithoutCopy, reload]);

  const isBackOnPage = trouble !== null && !isForTheQuestion(trouble);
  const number = typed.trim();
  return {
    state,
    reload,
    online,
    organisationName,
    signInHref,
    bookHref,
    current,
    typed,
    number,
    saved,
    trouble,
    corrections,
    problem: isEmpty
      ? ("till.problem.empty" as const)
      : trouble?.kind === "notATill"
        ? ("till.problem.notATill" as const)
        : null,
    isBusy: save.state.kind === "running",
    isAsking: isAsking && !isBackOnPage,
    type: (next: string) => {
      setTyped(next);
      setIsEmpty(false);
      if (trouble) save.reset();
    },
    ask: () => {
      if (number === "") {
        setIsEmpty(true);
        setCorrections((count) => count + 1);
        return;
      }
      if (trouble) save.reset();
      setIsAsking(true);
    },
    goBack: () => {
      setIsAsking(false);
      // Only the server can say whether it was saved.
      if (trouble?.kind === "unknown") reload();
    },
    confirm: () => {
      if (current) void save.run({ version: current.version, number });
    },
  };
}

export type TillFormWorkflow = ReturnType<typeof useTillForm>;
