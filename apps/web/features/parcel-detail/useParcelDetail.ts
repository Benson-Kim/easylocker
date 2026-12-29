"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";

import { useMutation } from "../../lib/api/useMutation";
import { useTimeFormat } from "../../lib/format/TimeZoneProvider";
import { formatMoney } from "../../lib/format/values";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { useLoad } from "../../lib/useLoad";
import { actionProblem, needsReload, parcelScreen } from "./model";
import type { CancelReason, ParcelDetailPort } from "./port";

const MINUTE = 60_000;
const STALE_AFTER = 15 * MINUTE;

export type ParcelAction = "cancel" | "return" | "deny";

export interface ParcelLinks {
  another?: string;
  label?: string;
  problem?: string;
  /** Where a payment on delivery is answered. */
  payment?: string;
  /** Where somebody says that they never got what our staff wrote down as theirs. */
  withMe?: string;
}

export interface ParcelDetailOptions {
  port: ParcelDetailPort;
  parcelId: string;
  online: boolean;
  /** Whether this person may take a place again. The server decides in the end. */
  canKeepPlace: boolean;
  /** Whether this person may ask for a parcel back, and so may say that nobody did. */
  canDeny?: boolean;
  /** Pages that can start from this parcel. One that is missing is not offered. */
  links?: ParcelLinks;
  startsAsking?: ParcelAction | null;
  /** Whether refunds really run. The server still has to say so for each parcel. */
  promisesRefund?: boolean;
}

export function useParcelDetail(options: ParcelDetailOptions) {
  const { port, parcelId, online, canKeepPlace, links = {}, startsAsking = null } = options;
  const { promisesRefund = false, canDeny = false } = options;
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
  /** Stays for a repeat after a lost answer, so that the same is asked again. */
  const [hasPromised, setHasPromised] = useState(false);
  const finish = (action: ParcelAction) => {
    setOpen(null);
    setDone(action);
    reload();
  };
  const cancel = useMutation(port.cancel, () => finish("cancel"));
  const giveBack = useMutation(port.requestReturn, () => finish("return"));
  const deny = useMutation(port.denyAsking, () => finish("deny"));

  const current = open === "return" ? giveBack : open === "deny" ? deny : cancel;
  const problem = actionProblem(current.state);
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
    canDeny,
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
      isBusy: current.state.kind === "running",
      /** False when the newest copy says the moment for this has passed. */
      isStillPossible:
        open === "deny"
          ? parcel?.askedBack?.staffReason === "SELLER_ASKED" && problem?.kind !== "alreadySaid"
          : open === "return"
            ? !!parcel?.canRequestReturn
            : !!parcel?.canCancel,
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
        deny.reset();
        setDone(null);
        setReason(null);
        setNote("");
        setHasPromised(false);
        setIsReasonMissing(false);
        setOpen(action);
      },
      close: () => setOpen(null),
      confirm: () => {
        if (!parcel) return;
        const { id, version } = parcel;
        const willPayBack = problem?.kind === "payBack" || hasPromised;
        setHasPromised(willPayBack);
        if (open === "return") void giveBack.run({ parcelId: id, version, willPayBack });
        else if (open === "deny") void deny.run({ parcelId: id });
        else if (reason === null) setIsReasonMissing(true);
        else void cancel.run({ parcelId: id, version, reason, note: note.trim(), willPayBack });
      },
    },
  };
}

export type ParcelDetailWorkflow = ReturnType<typeof useParcelDetail>;
