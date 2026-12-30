"use client";

import { useEffect, useEffectEvent } from "react";

/** The address a click would open in this tab. Null for anything the browser can do by itself. */
function pageAskedFor(event: MouseEvent): string | null {
  if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return null;
  const link = event.target instanceof Element ? event.target.closest("a[href]") : null;
  if (!link || link.hasAttribute("download") || link.getAttribute("target")) return null;
  const href = link.getAttribute("href") ?? "";
  return href.startsWith("/") ? href : null;
}

/**
 * A page of ours comes from the server. Following a link to one without a network ends on the
 * browser's own error page, and everything typed here is gone with the page.
 */
export function useOfflineLinks(onHeld: () => void): void {
  const hold = useEffectEvent((event: MouseEvent) => {
    if (navigator.onLine || pageAskedFor(event) === null) return;
    event.preventDefault();
    event.stopPropagation();
    onHeld();
  });
  useEffect(() => {
    const listener = (event: MouseEvent) => hold(event);
    document.addEventListener("click", listener, true);
    return () => document.removeEventListener("click", listener, true);
  }, []);
}
