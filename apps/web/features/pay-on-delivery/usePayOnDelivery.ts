"use client";

import { useEffect, useMemo, useState } from "react";

import { useMutation } from "../../lib/api/useMutation";
import { useNow } from "../../lib/clock/ClockProvider";
import { useTimeFormat } from "../../lib/format/TimeZoneProvider";
import { isTooLong, LONGEST } from "../../lib/format/limits";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { useKeptPlace } from "../../lib/listPlace";
import { usePaged } from "../../lib/usePaged";
import { answerTrouble, changedWords, paymentRow, paymentSections } from "./model";
import type {
  Answer,
  Answered,
  AnswerKind,
  AnswerRequest,
  DuePayment,
  PayOnDeliveryPort,
  WaiveReason,
} from "./port";

export interface Asking {
  kind: AnswerKind;
  /** As it was on screen when the person began to answer. */
  payment: DuePayment;
}

export interface PayOnDeliveryOptions {
  port: PayOnDeliveryPort;
  online: boolean;
  /** Where a till is set. Null for whoever may not do that. */
  tillHref: string | null;
  onLoaded?: ((asOf: number) => void) | undefined;
  startsAsking?: Asking | null;
}

/** The answer just given, on a list that was read before it. */
function withAnswer(payment: DuePayment, answered: DuePayment | undefined): DuePayment {
  return answered && answered.version > payment.version ? answered : payment;
}

function answeredPayment(
  payment: DuePayment,
  { answer }: AnswerRequest,
  { version, status, at }: Answered,
): DuePayment {
  const waived = answer.kind === "waive" ? answer : null;
  return {
    ...payment,
    version,
    status,
    pausedSince: null,
    answer: { at, by: "you", reason: waived?.reason ?? null, note: waived?.note || null },
  };
}

export function usePayOnDelivery(options: PayOnDeliveryOptions) {
  const { port, online, tillHref, onLoaded, startsAsking = null } = options;
  const messages = useLanguage();
  const format = useTimeFormat();
  const now = useNow();
  const list = usePaged({ load: port.load, online, onLoaded, kept: useKeptPlace() });
  const { state, reload, paging } = list;

  const [asking, setAsking] = useState<Asking | null>(startsAsking);
  const [isOpen, setIsOpen] = useState(startsAsking !== null);
  const [reason, setReason] = useState<WaiveReason | null>(null);
  const [note, setNote] = useState("");
  const [missing, setMissing] = useState<"reason" | "note" | null>(null);
  const [answered, setAnswered] = useState<Readonly<Record<string, DuePayment>>>({});
  const [done, setDone] = useState<Asking | null>(null);

  const answering = useMutation(port.answer, (given, request) => {
    if (!asking) return;
    const payment = answeredPayment(asking.payment, request, given);
    setAnswered((before) => ({ ...before, [payment.parcelId]: payment }));
    setDone({ kind: asking.kind, payment });
    setIsOpen(false);
    reload();
  });
  const trouble = answerTrouble(answering.state);
  const failed = answering.state.kind === "failed" ? answering.state.failure.problem : null;
  const isChanged = trouble?.kind === "changed";
  useEffect(() => {
    if (isChanged) reload();
  }, [isChanged, reload]);

  const moment = useMemo(() => ({ now, format }), [now, format]);
  const rows = useMemo(
    () =>
      state.kind === "ready"
        ? state.value.payments.map((one) =>
            paymentRow(withAnswer(one, answered[one.parcelId]), moment, messages),
          )
        : [],
    [state, answered, moment, messages],
  );
  const isWhole = paging.page === 1 && paging.next === null;

  const isUnknown = trouble?.kind === "unknown";
  const answerOf = (kind: AnswerKind): Answer | null => {
    if (kind !== "waive") return { kind };
    return reason && { kind, reason, note: note.trim() };
  };

  return {
    list,
    rows,
    sections: paymentSections(rows, isWhole, messages),
    online,
    tillHref,
    hasTill: state.kind === "ready" ? state.value.hasTill : null,
    done,
    /** Someone or something was faster. The answer was not kept. */
    changed:
      isChanged && asking && failed
        ? changedWords(asking.payment, port.inClash(failed), moment, messages)
        : null,
    ask: (kind: AnswerKind, payment: DuePayment) => {
      answering.reset();
      setDone(null);
      setReason(null);
      setNote("");
      setMissing(null);
      setAsking({ kind, payment });
      setIsOpen(true);
    },
    dialog: {
      asking,
      isOpen: isOpen && !isChanged,
      trouble: isChanged || trouble?.kind === "noteNeeded" ? null : trouble,
      isBusy: answering.state.kind === "running",
      /** Asking again has to be about the very same answer. */
      isUnknown,
      reason,
      note,
      missing: trouble?.kind === "noteNeeded" ? "note" : missing,
      setReason: (next: WaiveReason) => {
        setReason(next);
        setMissing(null);
      },
      setNote: (next: string) => {
        setNote(next);
        setMissing(null);
        if (trouble?.kind === "noteNeeded") answering.reset();
      },
      close: () => {
        setIsOpen(false);
        // Only the server can say whether it happened, or what is there now.
        if (isUnknown || trouble?.kind === "gone") reload();
      },
      confirm: () => {
        if (!asking) return;
        const { kind, payment } = asking;
        const answer = answerOf(kind);
        if (!answer) return setMissing("reason");
        if (answer.kind === "waive" && answer.reason === "OTHER" && answer.note === "") {
          return setMissing("note");
        }
        if (answer.kind === "waive" && isTooLong(answer.note, LONGEST.note)) {
          return setMissing("note");
        }
        const { parcelId, version } = payment;
        void answering.run({ parcelId, version, answer });
      },
    },
  };
}

export type PayOnDeliveryWorkflow = ReturnType<typeof usePayOnDelivery>;
