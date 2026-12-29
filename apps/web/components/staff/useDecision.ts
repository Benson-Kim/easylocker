"use client";

import { useEffect, useId, useRef, useState } from "react";

import { type Unsettled, useMutation } from "../../lib/api/useMutation";
import { useClock } from "../../lib/clock/ClockProvider";
import { hasMessage } from "../../lib/i18n/translate";
import { heldFor, noteTyped, takeHeld } from "../../lib/kept/typed";
import { moveTo } from "../moveTo";
import { useStaff } from "./StaffContext";
import { hasMovedOn, troubleOf } from "./trouble";
import type { RecordState } from "./useRecord";

export interface DecisionOptions<Input, Answer> {
  /** Names the step and its record, so that one without an answer is known again after signing in. */
  step: string;
  write: (input: Input, key: string) => Promise<Answer>;
  /** What the decision is about. Null for making something new, which has nothing to look up. */
  record: RecordState<{ asOf: number; version: number }> | null;
  /**
   * What changes when the decision was made, for a decision that leaves the record's own version.
   * Null when nothing here can tell.
   */
  version?: number | null;
  onDone?: (answer: Answer, input: Input) => void;
}

interface Sent<Input> extends Unsettled<Input> {
  version: number | null;
  about: string | null;
}

/** What the record says after an answer was lost: it moved, it is as it was, or it cannot tell. */
export type LostOutcome = "moved" | "same" | "notShown" | "stillUnknown";

/**
 * One decision about one record: asked in a dialog, sent once, and never taken as done or as not
 * done when the answer is lost. What the person typed is theirs until the decision is made.
 */
export function useDecision<Input, Answer>(options: DecisionOptions<Input, Answer>) {
  const { step, write, record, onDone } = options;
  const { onRightsLost, personId } = useStaff();
  const clock = useClock();
  const sentStep = `${step}:sent`;
  const [resumed] = useState(
    () => (heldFor(personId, clock())?.steps[sentStep] as Sent<Input> | undefined) ?? null,
  );
  const id = useId();
  const isLatest = !record || record.latest === id;
  const [isOpen, setIsOpen] = useState(false);
  const [isDone, setIsDone] = useState(false);
  const [looked, setLooked] = useState<{ version: number | null } | null>(
    resumed && { version: resumed.version },
  );
  const [asked, setAsked] = useState<{ input: Input } | null>(resumed);
  const [about, setAbout] = useState<string | null>(resumed?.about ?? null);
  const opener = useRef<HTMLElement | null>(null);
  const news = useRef<HTMLDivElement>(null);

  const known = record?.state.kind === "ready" ? record.state : null;
  const version = options.version === undefined ? (known?.value.version ?? null) : options.version;

  const setLatest = record?.setLatest;
  useEffect(() => {
    if (!resumed) return;
    takeHeld(personId, sentStep, clock());
    noteTyped(personId, sentStep, resumed);
    setLatest?.(id);
  }, [resumed, personId, sentStep, clock, setLatest, id]);

  const sending = useMutation(
    write,
    (answer, input) => {
      setIsOpen(false);
      setIsDone(true);
      record?.reload();
      onDone?.(answer, input);
    },
    {
      resumed,
      onUnsettled: (unsettled) =>
        noteTyped(personId, sentStep, unsettled ? { ...unsettled, version, about } : undefined),
    },
  );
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

  const outcome = (): LostOutcome | null => {
    if (looked === null || record?.isLoading) return null;
    if (!known || known.isRefreshFailed) return "stillUnknown";
    if (looked.version === null) return "notShown";
    if (version === null) return "stillUnknown";
    return version === looked.version ? "same" : "moved";
  };
  const lost = outcome();
  const isUnknown = trouble?.kind === "unknown";

  const lookAgain = record
    ? () => {
        setLooked({ version });
        setIsOpen(false);
        record.reload();
      }
    : null;

  /** While nobody knows what became of the last one about the same thing, that comes first. */
  const begin = (subject: string | null) => {
    opener.current = document.activeElement as HTMLElement | null;
    const isSettled = lost === "same" || lost === "moved";
    if (!isUnknown || isSettled || subject !== about) sending.reset();
    setAbout(subject);
    record?.setLatest(id);
    setIsDone(false);
    setLooked(null);
    setIsOpen(true);
  };

  return {
    isOpen: isOpen && !isOver,
    isBusy: sending.state.kind === "running",
    isDone: isDone && isLatest,
    /** Shown inside the dialog, beside what the person can change. */
    problem: isOver ? null : trouble,
    /** Shown on the page, because the question itself has gone. */
    moved: isOver && isLatest ? trouble : null,
    lost: isLatest ? lost : null,
    news,
    open: () => begin(null),
    /** The same, for one of several things that this decision can be about. */
    openAbout: begin,
    /** Not while it is being sent: the question stays until something is known. */
    close: () => {
      if (sending.state.kind === "running") return;
      if (isUnknown && lookAgain) lookAgain();
      else setIsOpen(false);
    },
    send: (input: Input) => {
      setAsked({ input });
      void sending.run(input);
    },
    /** Reads the record again, which is how to find out. Null when there is no record yet. */
    lookAgain,
    /** The same request with the same key, for when nothing on the record can tell. */
    repeat: version === null && asked ? () => void sending.run(asked.input) : null,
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
