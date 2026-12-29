"use client";

import { useCallback, useState } from "react";

import { type MutationState, useMutation } from "../../lib/api/useMutation";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { useLoad } from "../../lib/useLoad";
import { addressOf, RECIPIENT_PATH } from "../recipient/address";
import type { BuyerLink, BuyerLinkPort } from "./port";

export interface BuyerLinkOptions {
  port: BuyerLinkPort;
  parcelId: string;
  online: boolean;
}

export type LinkTrouble =
  { kind: "tooMany"; until: number | null } | { kind: "noPermission" } | { kind: "failed" };

/** One whose answer was lost is never shown again, so it counts as not made. */
function troubleOf(state: MutationState): LinkTrouble | null {
  if (state.kind !== "failed") return null;
  const { status, retryAt } = state.failure.problem;
  if (status === 429) return { kind: "tooMany", until: retryAt };
  return status === 403 ? { kind: "noPermission" } : { kind: "failed" };
}

export function useBuyerLink({ port, parcelId, online }: BuyerLinkOptions) {
  const { t } = useLanguage();
  const load = useCallback((signal: AbortSignal) => port.load(parcelId, signal), [port, parcelId]);
  const { state, reload } = useLoad(load);
  const [link, setLink] = useState<BuyerLink | null>(null);
  const write = useCallback(
    (_: { count: number }, key: string) => port.make(parcelId, key),
    [port, parcelId],
  );
  const making = useMutation(write, (made) => setLink(made));
  // Every press asks for a link of its own, because the answer to an old press is not kept.
  const [count, setCount] = useState(0);
  const make = () => {
    setCount(count + 1);
    void making.run({ count });
  };

  const address = link
    ? `${window.location.origin}${addressOf(RECIPIENT_PATH, "link")}/${link.token}`
    : null;
  const message = address && t("buyerLink.message", { link: address });
  const canShare = message !== null && typeof navigator.share === "function";
  const share = async () => {
    try {
      if (message) await navigator.share({ text: message });
    } catch {
      // Closed without choosing. The link is still on the page, with a button to copy it.
    }
  };
  return {
    state,
    reload,
    online,
    parcelId,
    link,
    message,
    make,
    isMaking: making.state.kind === "running",
    trouble: troubleOf(making.state),
    share: canShare ? () => void share() : null,
  };
}

export type BuyerLinkWorkflow = ReturnType<typeof useBuyerLink>;
