"use client";

import { useCallback, useEffect, useMemo, useRef, useState, useSyncExternalStore } from "react";

import { ApiFailure } from "../../lib/api/failure";
import { newIdempotencyKey } from "../../lib/api/intent";
import { ORGANISATION_CHANGED, type Problem, type ProblemCode } from "../../lib/api/problem";
import { useClock } from "../../lib/clock/ClockProvider";
import {
  afterRefusal,
  type Attempt,
  type Draft,
  type DraftOwner,
  draftState,
  type DraftStore,
  isKeySpent,
  SENT_BEFORE,
  type Unfinished,
} from "./drafts";
import type { BookingPort, Receipt } from "./port";

export type SendResult =
  | { kind: "booked"; receipt: Receipt }
  | { kind: "refused"; problem: Problem; draft: Draft }
  /** The server never looked at the booking, so nothing about it changed. */
  | { kind: "notLookedAt"; problem: Problem }
  | { kind: "noReply" };

const FIRST_RETRY_MS = 15_000;
const LAST_RETRY_MS = 5 * 60_000;

export interface OutboxOptions {
  store: DraftStore;
  book: BookingPort["book"];
  owner: DraftOwner;
  online: boolean;
}

const none: readonly Draft[] = [];

const PRICE_CHANGED = "price_changed" satisfies ProblemCode;

/** Also a 429, but it answers this very booking and can last a day, so asking again is no use. */
const PAY_ON_DELIVERY_PAUSED = "pay_on_delivery_paused";

/** Turned away before the booking itself was read. An earlier try may still have gone through. */
function isNotLookedAt({ status, code }: Problem): boolean {
  if (code === PAY_ON_DELIVERY_PAUSED) return false;
  return [401, 403, 429].includes(status) || code === ORGANISATION_CHANGED;
}

/**
 * Sends confirmed bookings and keeps asking while there was no answer. It runs only while a page
 * is open, and always with the key the booking was confirmed with.
 */
export function useOutbox({ store, book, owner, online }: OutboxOptions) {
  const clock = useClock();
  const drafts = useSyncExternalStore(
    store.subscribe,
    () => store.list(owner),
    () => none,
  );
  const elsewhere = useSyncExternalStore(
    store.subscribe,
    () => store.countElsewhere(owner),
    () => 0,
  );
  const [sending, setSending] = useState<string | null>(null);
  const [sent, setSent] = useState<{ count: number; at: number } | null>(null);
  const [tries, setTries] = useState(0);
  /** By draft, for a page that was still waiting when the answer came. */
  const [receipts, setReceipts] = useState<Readonly<Record<string, Receipt>>>({});
  const inFlight = useRef(new Map<string, Promise<SendResult>>());

  const send = useCallback(
    (draft: Draft, attempt: Attempt): Promise<SendResult> => {
      const running = inFlight.current.get(draft.id);
      if (running) return running;
      const savedAt = draft.attempt ? draft.savedAt : clock();
      const confirmed: Draft = { ...draft, savedAt, attempt, refusal: null };
      const work = async (): Promise<SendResult> => {
        // Kept before it leaves, so closing the page cannot lose the key.
        store.save(owner, confirmed);
        setSending(draft.id);
        try {
          const receipt = await book(attempt.request, confirmed.key);
          store.remove(owner, draft.id);
          setReceipts((before) => ({ ...before, [draft.id]: receipt }));
          return { kind: "booked", receipt };
        } catch (error) {
          if (!(error instanceof ApiFailure) || !error.isRefusal) return { kind: "noReply" };
          const { problem } = error;
          if (isNotLookedAt(problem)) {
            store.save(owner, { ...draft, savedAt: clock() });
            return { kind: "notLookedAt", problem };
          }
          const { code, reference, details } = problem;
          // The price it changed to is asked for again, so an old one is never kept.
          const refusal =
            code === PRICE_CHANGED ? { code, reference } : { code, reference, details };
          const refused = afterRefusal(
            { ...confirmed, savedAt: clock() },
            refusal,
            newIdempotencyKey,
          );
          if (code === SENT_BEFORE && !draft.attempt) store.remove(owner, draft.id);
          else store.save(owner, refused);
          return { kind: "refused", problem, draft: refused };
        } finally {
          setSending(null);
          inFlight.current.delete(draft.id);
        }
      };
      const result = work();
      inFlight.current.set(draft.id, result);
      return result;
    },
    [store, book, owner, clock],
  );

  const unanswered = useMemo(
    () => drafts.filter((draft) => draftState(draft) === "noReply"),
    [drafts],
  );
  const hasUnanswered = unanswered.length > 0;
  const latest = useRef(unanswered);
  useEffect(() => {
    latest.current = unanswered;
  });

  const ask = useCallback(async () => {
    let booked = 0;
    for (const draft of latest.current) {
      const isRunning = inFlight.current.has(draft.id);
      if (!draft.attempt || isRunning || isKeySpent(draft, clock())) continue;
      const result = await send(draft, draft.attempt);
      if (result.kind === "booked") booked += 1;
    }
    if (booked > 0) setSent({ count: booked, at: clock() });
  }, [send, clock]);

  useEffect(() => {
    if (!online || !hasUnanswered) {
      setTries(0);
      return;
    }
    const wait = tries === 0 ? 0 : Math.min(FIRST_RETRY_MS * 2 ** (tries - 1), LAST_RETRY_MS);
    const timer = setTimeout(() => {
      void ask().finally(() => setTries((count) => count + 1));
    }, wait);
    return () => clearTimeout(timer);
  }, [online, hasUnanswered, tries, ask]);

  return {
    drafts,
    elsewhere,
    sending,
    sent,
    receipts,
    send,
    /** Asks now about everything without an answer, each with its own key. */
    askAgain: ask,
    isReadable: store.isReadable,
    save: useCallback((draft: Draft) => store.save(owner, draft), [store, owner]),
    unfinished: useCallback(() => store.unfinished(owner), [store, owner]),
    keepUnfinished: useCallback(
      (unfinished: Unfinished) => store.keepUnfinished(owner, unfinished),
      [store, owner],
    ),
    holdings: useCallback(() => store.holdings(owner.personId), [store, owner]),
    dropUnfinished: useCallback(
      (draftId: string) => store.dropUnfinished(owner, draftId),
      [store, owner],
    ),
    remove: useCallback((draftId: string) => store.remove(owner, draftId), [store, owner]),
  };
}

export type Outbox = ReturnType<typeof useOutbox>;
