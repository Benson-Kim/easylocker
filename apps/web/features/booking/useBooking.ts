"use client";

import { useCallback, useEffect, useEffectEvent, useMemo, useRef, useState } from "react";

import { ApiFailure } from "../../lib/api/failure";
import { intentAfter, intentFor, newIdempotencyKey } from "../../lib/api/intent";
import type { Problem } from "../../lib/api/problem";
import { useClock } from "../../lib/clock/ClockProvider";
import { priceChangeOf } from "./adapter";
import { type Draft, type DraftRefusal, draftState, isKeySpent, newDraft } from "./drafts";
import { keptForm } from "./keeping";
import {
  type BookingForm,
  type BookingRules,
  bookingRequest,
  changedFields,
  type FieldProblems,
  hasProblems,
  isStarted,
  listedArea,
  problemsIn,
  problemsLeft,
  quoteRequestOf,
  type Section,
  SECTIONS,
  type Step,
  stepsFor,
} from "./model";
import {
  type BookingPort,
  ORGANISATION_CHANGED,
  type PriceChange,
  type QuoteOption,
  type Receipt,
} from "./port";
import { fieldProblemsFrom, refusalFor, sectionOf } from "./refusals";
import { useBookingRules } from "./useBookingRules";
import type { Outbox } from "./useOutbox";
import { useQuote } from "./useQuote";
import { useStepHistory } from "./useStepHistory";

export type BookingResult =
  | { kind: "booked"; receipt: Receipt }
  /** Sent, and nobody can say yet whether it arrived. */
  | { kind: "noReply"; isTooOldToAsk: boolean; sentAt: number }
  /** Kept on this device. It is not a booking. `isKept` is false when only this page holds it. */
  | { kind: "saved"; isKept: boolean; savedAt: number };

/** Why the last try did not book anything. */
export interface BookingRefusal extends DraftRefusal {
  /** The server's own words, for a code this page does not know. */
  message: string;
}

/** Why the page moved to a part nobody asked to open. */
export interface Guide {
  why: "opened" | "changed";
  section: Section;
}

/** Where the person last sent from. It belongs to the device, not to a booking. */
export interface CollectionArea {
  read: () => string;
  write: (area: string) => void;
}

export interface BookingOptions {
  port: BookingPort;
  outbox: Outbox;
  online: boolean;
  /** A booking to go on with, or null for a new one. */
  initial: Draft | null;
  collectionArea: CollectionArea;
  /** The session no longer works for this organisation, or has ended. */
  onSessionLost: () => void;
  startsAt?: Step;
  /** Whether a recipient can really pay when the parcel is handed over. */
  offersPayOnDelivery: boolean;
}

export function useBooking(options: BookingOptions) {
  const { port, outbox, online, initial, collectionArea, onSessionLost } = options;
  const { startsAt = "recipient", offersPayOnDelivery } = options;
  const clock = useClock();
  const [held, setDraft] = useState<Draft>(() => {
    if (initial) return initial;
    const fresh = newDraft(newIdempotencyKey, clock());
    return { ...fresh, form: { ...fresh.form, fromArea: collectionArea.read() } };
  });
  const [problems, setProblems] = useState<FieldProblems>({});
  const [refusal, setRefusal] = useState<BookingRefusal | null>(
    initial?.refusal ? { ...initial.refusal, message: "" } : null,
  );
  const [priceChange, setPriceChange] = useState<PriceChange | null>(null);
  /** Counts the times something was found wrong, so the page can go to it each time. */
  const [corrections, setCorrections] = useState(0);
  const [isSending, setIsSending] = useState(false);
  const [ownResult, setOwnResult] = useState<BookingResult | null>(null);

  const known = useBookingRules(port, online);
  const { areas, goods, collection } = known;
  const rules = useMemo<BookingRules>(
    () => ({ areas, goods, payOnDelivery: offersPayOnDelivery }),
    [areas, goods, offersPayOnDelivery],
  );
  const fromArea = collection === undefined ? held.form.fromArea : (collection?.area ?? "");
  const draft = useMemo<Draft>(
    () => (held.form.fromArea === fromArea ? held : { ...held, form: { ...held.form, fromArea } }),
    [held, fromArea],
  );
  const { form } = draft;
  const request = useMemo(() => quoteRequestOf(form, rules), [form, rules]);
  const quote = useQuote({ ask: port.quote, request, online });
  const offered =
    quote.state.kind === "ready"
      ? (quote.state.quote.options.find(({ service }) => service === form.service) ?? null)
      : null;
  const option: QuoteOption | null =
    offered && priceChange
      ? { ...offered, quote: priceChange.quote, total: priceChange.after }
      : offered;

  /** A price is on screen, but something it depends on is being asked for again. */
  const isChecking = online && (known.isLoading || quote.isLoading);

  const stored = outbox.drafts.find(({ id }) => id === draft.id) ?? null;
  const receipt = outbox.receipts[draft.id];
  const isUnanswered = stored !== null && draftState(stored) === "noReply" && !isSending;
  const result: BookingResult | null = receipt
    ? { kind: "booked", receipt }
    : isUnanswered
      ? {
          kind: "noReply",
          isTooOldToAsk: isKeySpent(stored, clock()),
          sentAt: stored.attempt?.confirmedAt ?? stored.savedAt,
        }
      : ownResult;

  const { step: remembered, show } = useStepHistory({
    booking: draft.id,
    startsAt,
    isSending,
    isOver: result !== null,
  });
  const steps = stepsFor(form, rules);
  /** The step that was open may not be asked for any more. */
  const step = steps.includes(remembered) ? remembered : "service";

  // An answer to an earlier try can arrive while this page waits for it.
  if (stored && stored.refusal && draft.attempt && !isSending) {
    setDraft({ ...stored, form });
    setRefusal({ ...stored.refusal, message: "" });
  }

  const { keepUnfinished, dropUnfinished } = outbox;
  const isFinished = result !== null && result.kind !== "noReply";
  const hasWork = result === null && isStarted(form);
  /** A stored draft that was only opened is safe where it is. */
  const isAsStored =
    stored !== null && JSON.stringify(stored.form) === JSON.stringify(keptForm(form));
  const isKeeping = useRef(false);
  const isLostOnLeaving = useRef(false);
  const [isRefusedByBrowser, setIsRefusedByBrowser] = useState(false);
  useEffect(() => {
    if (hasWork && (isKeeping.current || !isAsStored)) {
      isKeeping.current = true;
      isLostOnLeaving.current = !keepUnfinished({ draft, step, changedAt: clock() });
      setIsRefusedByBrowser(isLostOnLeaving.current);
    } else if (isFinished || (result === null && !hasWork)) {
      isKeeping.current = false;
      isLostOnLeaving.current = false;
      dropUnfinished(draft.id);
    }
  }, [hasWork, isFinished, isAsStored, result, draft, step, clock, keepUnfinished, dropUnfinished]);
  useEffect(() => {
    const warn = (event: BeforeUnloadEvent) => {
      if (isLostOnLeaving.current) event.preventDefault();
    };
    window.addEventListener("beforeunload", warn);
    return () => window.removeEventListener("beforeunload", warn);
  }, []);

  const setForm = useCallback(
    (next: BookingForm) => {
      setDraft((before) => ({ ...before, form: next }));
      setProblems((before) => problemsLeft(before, changedFields(form, next)));
    },
    [form],
  );
  const change = useCallback((values: Partial<BookingForm>) => {
    setDraft((before) => ({ ...before, form: { ...before.form, ...values } }));
    setPriceChange(null);
    const changed = Object.keys(values) as (keyof BookingForm)[];
    setProblems((before) => problemsLeft(before, changed));
  }, []);

  const [guide, setGuide] = useState<Guide | null>(null);
  /** One part is being put right, and the review is where the person wants to be. */
  const [fixing, setFixing] = useState<Guide["why"] | null>(null);

  const isFixing = fixing !== null && step !== "review";

  const problemsFound = (sections: readonly Section[]): FieldProblems => {
    const checked = online ? sections : sections.filter((section) => section !== "service");
    const found = problemsIn(form, checked, rules);
    if (!online) {
      // These can only be answered online, and are asked for before the draft is sent.
      if (collection === undefined) delete found.fromArea;
      if (goods === null) delete found.refusedGoods;
      if (!form.place) delete found.place;
      if (!form.dropOff) delete found.dropOff;
      if (initial) {
        // Asked again when it is sent, however it is answered here.
        if (!form.phoneAgain) delete found.phoneAgain;
        delete found.refusedGoods;
        delete found.acceptsRule;
      }
    }
    const isGone = quote.state.kind === "ready" && form.service !== null && !offered;
    if (isGone && checked.includes("service")) found.service ??= "book.problem.serviceGone";
    return found;
  };
  /** Shows what is wrong and goes to the first place it can be fixed. */
  const isAccepted = (sections: readonly Section[], why: Guide["why"] | null = null): boolean => {
    const found = problemsFound(sections);
    const first = sectionOf(found);
    setGuide(why && first && first !== step ? { why, section: first } : null);
    // Nobody has been asked these yet, so they are not mistakes.
    setProblems(why === "opened" ? {} : found);
    if (first) {
      if (step === "review") setFixing(why ?? "changed");
      show(first);
      setCorrections((count) => count + 1);
    }
    return !hasProblems(found);
  };
  const toReview = () => {
    setFixing(null);
    unchecked.current = "changed";
    show("review");
  };

  const unchecked = useRef<Guide["why"] | null>(initial ? "opened" : null);
  const isSettled = online && !known.isLoading && quote.state.kind !== "loading";
  const checkReview = useEffectEvent(() => {
    const why = unchecked.current;
    unchecked.current = null;
    if (why) isAccepted(SECTIONS, why);
  });
  // What only the server knows may have changed, or was never asked without a network.
  useEffect(() => {
    if (isSettled && step === "review") checkReview();
  }, [isSettled, step]);

  const refuse = (problem: Problem) => {
    const { code, reference, message, details } = problem;
    if (code === ORGANISATION_CHANGED || problem.status === 401) onSessionLost();
    const answer = refusalFor(code);
    const found = fieldProblemsFrom(problem.fields);
    if (answer?.field) found[answer.field] = answer.message;
    setProblems(found);
    setRefusal({ code, reference, message, details });
    const changed = priceChangeOf(problem);
    setPriceChange(changed);
    if (answer?.needsNewRules) known.reload();
    if (answer?.needsNewPrice && !changed) quote.reload();
    const section = sectionOf(found);
    setGuide(null);
    if (section) {
      setFixing("changed");
      show(section);
    }
    setCorrections((count) => count + 1);
  };

  /** Null when the address could not be entered, and then nothing was booked either. */
  const withAddress = async (current: Draft): Promise<Draft | null> => {
    const { form: typed } = current;
    if (typed.kind !== "DOOR") return current;
    const input = {
      text: typed.address.trim(),
      landmark: typed.landmark.trim() || null,
      area: listedArea(typed.toArea, rules),
    };
    const intent = intentFor(current.addressIntent, input, newIdempotencyKey);
    if (current.address?.request === intent.request) return current;
    setDraft({ ...current, addressIntent: intent });
    try {
      const id = await port.enterAddress(input, intent.key);
      const next = { ...current, addressIntent: null, address: { id, request: intent.request } };
      setDraft(next);
      return next;
    } catch (error) {
      setDraft({ ...current, addressIntent: intentAfter(intent, error) });
      if (error instanceof ApiFailure && error.isRefusal) refuse(error.problem);
      else setRefusal({ code: "not_sent", reference: null, message: "" });
      return null;
    }
  };

  const saveForLater = () => {
    const savedAt = clock();
    const isKept = outbox.save({ ...draft, savedAt, attempt: null });
    setOwnResult({ kind: "saved", isKept, savedAt });
  };

  const confirm = async () => {
    if (isSending || !isAccepted(SECTIONS)) return;
    if (!online) {
      saveForLater();
      return;
    }
    if (!option || isChecking) return;
    setIsSending(true);
    setRefusal(null);
    try {
      const ready = await withAddress(draft);
      if (!ready) return;
      const attempt = {
        request: bookingRequest(ready.form, option, ready.address?.id ?? null, rules),
        confirmedAt: clock(),
      };
      const answer = await outbox.send(ready, attempt);
      if (answer.kind === "refused") setDraft(answer.draft);
      if (answer.kind === "noReply") setDraft({ ...ready, attempt });
      if (answer.kind === "refused" || answer.kind === "notLookedAt") refuse(answer.problem);
      if (answer.kind === "booked") collectionArea.write(ready.form.fromArea.trim());
    } finally {
      setIsSending(false);
    }
  };

  return {
    draft,
    form,
    known,
    rules,
    step,
    problems,
    refusal,
    priceChange,
    quote,
    option,
    result,
    online,
    isSending,
    isChecking,
    corrections,
    isStored: stored !== null,
    /** Whether this device holds what was typed. Null while there is nothing of its own to hold. */
    keeping: !hasWork || isAsStored ? null : isRefusedByBrowser ? "refused" : "kept",
    change,
    setForm,
    collectionMoved: () => {
      setPriceChange(null);
      known.reload();
    },
    steps,
    guide,
    isFixing,
    /** The step the way back leads to. Null on the first one. */
    previous: isFixing ? "review" : (steps[steps.indexOf(step) - 1] ?? null),
    changeSection: (section: Section) => {
      setGuide(null);
      setFixing("changed");
      show(section);
    },
    next: () => {
      if (step === "review" || !isAccepted([step])) return;
      if (!isFixing) show(steps[steps.indexOf(step) + 1] ?? "review");
      else if (isAccepted(SECTIONS, fixing)) toReview();
    },
    back: () => {
      setGuide(null);
      setFixing(null);
      if (isFixing) {
        setProblems({});
        return show("review");
      }
      show(steps[steps.indexOf(step) - 1] ?? "recipient");
    },
    review: () => {
      if (isFixing && !isAccepted([step])) return;
      if (isAccepted(SECTIONS, isFixing ? fixing : null)) toReview();
    },
    confirm,
    askAgain: () => void outbox.askAgain(),
    isAsking: outbox.sending === draft.id,
    saveForLater,
    checkRecipient: () => isAccepted(["recipient"]),
    discard: () => outbox.remove(draft.id),
    /** An attempt without an answer stays in the drafts, but no longer opens in place of the form. */
    leave: () => dropUnfinished(draft.id),
  };
}

export type BookingWorkflow = ReturnType<typeof useBooking>;
