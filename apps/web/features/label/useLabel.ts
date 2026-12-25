"use client";

import { useCallback, useMemo, useRef, useState } from "react";

import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { useLoad } from "../../lib/useLoad";
import { drawLabel, pictureOf } from "./drawLabel";
import { labelWords, type Paper } from "./model";
import type { LabelPort } from "./port";
import { sharePicture } from "./sharePicture";

const MINUTE = 60_000;
const STALE_AFTER = 15 * MINUTE;

export interface LabelOptions {
  port: LabelPort;
  parcelId: string;
  online: boolean;
}

export function useLabel({ port, parcelId, online }: LabelOptions) {
  const messages = useLanguage();
  const load = useCallback((signal: AbortSignal) => port.load(parcelId, signal), [port, parcelId]);
  const { state, reload } = useLoad(load);
  const [paper, setPaper] = useState<Paper>("a6");
  const [sharing, setSharing] = useState<"idle" | "busy" | "saved" | "failed">("idle");
  const label = useRef<HTMLElement>(null);
  const parcel = state.kind === "ready" ? state.value : null;
  const words = useMemo(() => (parcel ? labelWords(parcel, messages) : null), [parcel, messages]);

  const share = async () => {
    const square = label.current?.querySelector("canvas");
    if (!words || !square) return setSharing("failed");
    setSharing("busy");
    try {
      const picture = await pictureOf(drawLabel(words, square));
      const how = await sharePicture(picture, `${words.scanned}.png`);
      setSharing(how === "saved" ? "saved" : "idle");
    } catch {
      setSharing("failed");
    }
  };
  return {
    state,
    reload,
    online,
    parcelId,
    staleAfter: online ? STALE_AFTER : undefined,
    isWithSeller: parcel?.isWithSeller ?? false,
    words,
    label,
    paper,
    setPaper,
    print: () => window.print(),
    share: () => void share(),
    sharing,
  };
}

export type LabelWorkflow = ReturnType<typeof useLabel>;
