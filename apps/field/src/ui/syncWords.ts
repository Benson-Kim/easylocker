import type { FieldStatus } from "../offline/statusFeed";
import type { useText } from "../i18n/translate";
import type { Tone } from "../theme/tokens";
import type { IconName } from "./icons";

export interface SyncWords {
  readonly tone: Tone | null;
  readonly icon: IconName;
  readonly words: string;
}

const OLD_MS = 12 * 3_600_000;

/**
 * The one line that is on every screen. The worst news wins. "All sent" needs an empty queue and
 * an answer from the server that this phone has really had.
 */
export function syncWords(
  status: FieldStatus,
  isOnline: boolean,
  nowMs: number,
  { t, count, times }: Pick<ReturnType<typeof useText>, "t" | "count" | "times">,
): SyncWords {
  const { pendingCount: n, leftCount: left, lastSync, stopped, log } = status;
  if (stopped !== null || log.state === "DAMAGED") {
    return { tone: "failed", icon: "stop", words: t("sync.stopped") };
  }
  if (!status.isCurrent) return { tone: "attention", icon: "attention", words: t("sync.unread") };
  if (status.clockOffsetMs !== null) {
    return { tone: "failed", icon: "clock", words: count("sync.clock", n) };
  }
  const at = lastSync?.outcome === "IN_SYNC" ? times.said(lastSync.atMs, nowMs) : null;
  const since = at === null ? t("sync.never") : t("sync.at", { time: at });
  if (!isOnline)
    return { tone: "attention", icon: "offline", words: `${count("sync.offline", n)} ${since}` };
  if (status.syncing && n > 0)
    return { tone: "sent", icon: "sync", words: count("sync.sending", n) };
  if (n > 0) {
    const isOld = (status.oldestUnsyncedAgeMs ?? 0) > OLD_MS;
    const words = `${count("sync.waiting", n)} ${since}`;
    return { tone: "attention", icon: isOld ? "clock" : "upload", words };
  }
  if (left > 0) return { tone: "attention", icon: "document", words: count("sync.left", left) };
  if (at === null) return { tone: null, icon: "dash", words: t("sync.nothing") };
  return { tone: null, icon: "tick", words: t("sync.sent", { time: at }) };
}
