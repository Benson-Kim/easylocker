"use client";

import { useEffect, useRef, useState } from "react";

import { useMutation } from "../../lib/api/useMutation";
import { hasMessage } from "../../lib/i18n/translate";
import { moveTo } from "../moveTo";
import { useStaff } from "./StaffContext";
import { hasMovedOn, troubleOf } from "./trouble";
import type { RecordState } from "./useRecord";

export interface DecisionOptions<Input, Answer> {
  write: (input: Input, key: string) => Promise<Answer>;
  /** What the decision is about. Null for making something new, which has nothing to look up. */
  record: RecordState<{ asOf: number; version: number }> | null;
  /** What changes when the decision was made, for a decision that leaves the record's own version. */
  version?: number | null;
  onDone?: (answer: Answer, input: Input) => void;
}

/** What the record says after an answer was lost: it moved, it is as it was, or nobody can tell. */
export type LostOutcome = "moved" | "same" | "stillUnknown";

/**
 * One decision about one record: asked in a dialog, sent once, and never taken as done or as not
 * done when the answer is lost. What the person typed is theirs until the decision is made.
 */
export function useDecision<Input, Answer>(options: DecisionOptions<Input, Answer>) {
  const { write, record, onDone } = options;
  const { onRightsLost } = useStaff();
  const [isOpen, setIsOpen] = useState(false);
  const [isDone, setIsDone] = useState(false);
  const [lostAt, setLostAt] = useState<number | null>(null);
  const opener = useRef<HTMLElement | null>(null);
  const news = useRef<HTMLDivElement>(null);

  const sending = useMutation(write, (answer, input) => {
    setIsOpen(false);
    setIsDone(true);
    record?.reload();
    onDone?.(answer, input);
  });
  const trouble =
    sending.state.kind === "failed" ? troubleOf(sending.state.failure, hasMessage) : null;
  const isOver = hasMovedOn(trouble);
  const isRightsLost = trouble?.kind === "noPermission";
  const reload = record?.reload;
  useEffect(() => {
    if (isOver) reload?.();
  }, [isOver, reload]);
  useEffect(() => {
    if (isRightsLost) onRightsLost();
  }, [isRightsLost, onRightsLost]);

  const known = record?.state.kind === "ready" ? record.state : null;
  const version = options.version === undefined ? (known?.value.version ?? null) : options.version;
  const lost = (): LostOutcome | null => {
    if (lostAt === null || record?.isLoading) return null;
    if (version === null || known?.isRefreshFailed) return "stillUnknown";
    return version === lostAt ? "same" : "moved";
  };

  return {
    isOpen: isOpen && !isOver,
    isBusy: sending.state.kind === "running",
    isDone,
    /** Shown inside the dialog, beside what the person can change. */
    problem: isOver ? null : trouble,
    /** Shown on the page, because the question itself has gone. */
    moved: isOver ? trouble : null,
    lost: lost(),
    news,
    open: () => {
      opener.current = document.activeElement as HTMLElement | null;
      sending.reset();
      setIsDone(false);
      setLostAt(null);
      setIsOpen(true);
    },
    close: () => setIsOpen(false),
    send: (input: Input) => void sending.run(input),
    /** Reads the record again, which is how to find out. Null when there is no record yet. */
    lookAgain:
      record && version !== null
        ? () => {
            setLostAt(version);
            sending.reset();
            setIsOpen(false);
            record.reload();
          }
        : null,
    onClosed: () => {
      if (news.current) return moveTo(news.current);
      if (opener.current?.isConnected) opener.current.focus();
      else document.querySelector<HTMLElement>("main h1")?.focus();
    },
  };
}

export type Decision<Input> = Omit<ReturnType<typeof useDecision<Input, unknown>>, "send"> & {
  send: (input: Input) => void;
};
/** For what shows a decision and does not make it. */
export type ShownDecision = Omit<Decision<never>, "send">;
