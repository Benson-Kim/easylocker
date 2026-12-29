"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";

import { useMutation } from "../../lib/api/useMutation";
import { useTimeFormat } from "../../lib/format/TimeZoneProvider";
import { formatMoney } from "../../lib/format/values";
import { isTooLong, LONGEST } from "../../lib/format/limits";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { useLoad } from "../../lib/useLoad";
import { actionProblem, needsReload, parcelScreen } from "./model";
import type { CancelReason, ParcelDetailPort } from "./port";

const MINUTE = 60_000;
const STALE_AFTER = 15 * MINUTE;

export type ParcelAction = "cancel" | "return";

export interface ParcelLinks {
  another?: string;
  label?: string;
  /** Where a link for the buyer is made. */
  buyer?: string;
  problem?: string;
  /** Where a payment on delivery is answered. */
  payment?: string;
}

export interface ParcelDetailOptions {
  port: ParcelDetailPort;
  parcelId: string;
  online: boolean;
  /** Whether this person may take a place again. The server decides in the end. */
  canKeepPlace: boolean;
  /** Pages that can start from this parcel. One that is missing is not offered. */
  links?: ParcelLinks;
  startsAsking?: ParcelAction | null;
  /** Whether refunds really run. The server still has to say so for each parcel. */
  promisesRefund?: boolean;
}

export function useParcelDetail(options: ParcelDetailOptions) {
  const { port, parcelId, online, canKeepPlace, links = {}, startsAsking = null } = options;
  const { promisesRefund = false } = options;
  const messages = useLanguage();
  const format = useTimeFormat();
  const load = useCallback((signal: AbortSignal) => port.load(parcelId, signal), [port, parcelId]);
  const { state, reload } = useLoad(load);
  const parcel = state.kind === "ready" ? state.value : null;

  const [open, setOpen] = useState<ParcelAction | null>(startsAsking);
  const [done, setDone] = useState<ParcelAction | null>(null);
  const [reason, setReason] = useState<CancelReason | null>(null);
  const [isReasonMissing, setIsReasonMissing] = useState(false);
  const [note, setNote] = useState("");
  const finish = (action: ParcelAction) => {
    setOpen(null);
    setDone(action);
    reload();
  };
  const cancel = useMutation(port.cancel, () => finish("cancel"));
  const giveBack = useMutation(port.requestReturn, () => finish("return"));

  const current = open === "return" ? giveBack : cancel;
  const problem = actionProblem(current.state);
  const isUnknown = problem?.kind === "unknown";
  const [keptUntil, setKeptUntil] = useState<number | null>(null);
  const keep = useMutation(port.keepPlace, (kept) => setKeptUntil(kept.keptUntil));
  const keepProblem = actionProblem(keep.state);
  const mustReload = needsReload(problem) || needsReload(keepProblem);
  useEffect(() => {
    if (mustReload) reload();
  }, [mustReload, reload]);

  const wasOnline = useRef(online);
  useEffect(() => {
    if (online && !wasOnline.current) reload();
    wasOnline.current = online;
  }, [online, reload]);

  const screen = useMemo(
    () => (parcel ? parcelScreen(parcel, messages, format) : null),
    [parcel, messages, format],
  );

  return {
    state,
    screen,
    reload,
    online,
    links,
    staleAfter: online ? STALE_AFTER : undefined,
    done,
    place: {
      isOffered: canKeepPlace,
      keptUntil:
        keptUntil === null
          ? null
          : messages.t("reference.at", {
              date: format.date(keptUntil),
              time: format.time(keptUntil),
            }),
      problem: keepProblem,
      isBusy: keep.state.kind === "running",
      keep: () => {
        setKeptUntil(null);
        void keep.run({ parcelId });
      },
    },
    dialog: {
      open,
      problem,
      isUnknown,
      isBusy: current.state.kind === "running",
      /** False when the newest copy says the moment for this has passed. */
      isStillPossible: open === "return" ? !!parcel?.canRequestReturn : !!parcel?.canCancel,
      /** The fee that comes back, in words. Null while nobody can promise it. */
      refund: promisesRefund && parcel?.refundOnCancel ? formatMoney(parcel.refundOnCancel) : null,
      reason,
      note,
      setReason: (next: CancelReason) => {
        setReason(next);
        setIsReasonMissing(false);
      },
      isReasonMissing,
      setNote,
      start: (action: ParcelAction) => {
        cancel.reset();
        giveBack.reset();
        setDone(null);
        setReason(null);
        setNote("");
        setIsReasonMissing(false);
        setOpen(action);
      },
      close: () => {
        setOpen(null);
        // Only the server can say whether it happened.
        if (isUnknown) reload();
      },
      confirm: () => {
        // The parcel may have been read again since, and be a newer version by now.
        if (isUnknown) return void current.again();
        if (!parcel) return;
        const { id, version } = parcel;
        if (open === "return") void giveBack.run({ parcelId: id, version });
        else if (reason === null) setIsReasonMissing(true);
        else if (isTooLong(note, LONGEST.note)) return;
        else void cancel.run({ parcelId: id, version, reason, note: note.trim() });
      },
    },
  };
}

export type ParcelDetailWorkflow = ReturnType<typeof useParcelDetail>;
