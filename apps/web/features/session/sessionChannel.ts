const CHANNEL = "session";
/** Whether somebody chose to leave, or anything else about the session is new. */
export type SessionNews = "signedOut" | "changed";

/** Tells other tabs of this browser that the session they share has changed. */
export function announceSessionChange(news: SessionNews = "changed"): void {
  if (typeof BroadcastChannel === "undefined") return;
  const channel = new BroadcastChannel(CHANNEL);
  channel.postMessage(news);
  channel.close();
}

export function onSessionChange(listener: (news: SessionNews) => void): () => void {
  if (typeof BroadcastChannel === "undefined") return () => undefined;
  const channel = new BroadcastChannel(CHANNEL);
  channel.addEventListener("message", ({ data }: MessageEvent<unknown>) =>
    listener(data === "signedOut" ? "signedOut" : "changed"),
  );
  return () => channel.close();
}
