"use client";

import { useSyncExternalStore } from "react";

function subscribe(onChange: () => void): () => void {
  window.addEventListener("online", onChange);
  window.addEventListener("offline", onChange);
  return () => {
    window.removeEventListener("online", onChange);
    window.removeEventListener("offline", onChange);
  };
}

const readClient = () => navigator.onLine;
const readServer = () => true;

/** False is certain. True only says there is a network, not that our server answers. */
export function useOnline(): boolean {
  return useSyncExternalStore(subscribe, readClient, readServer);
}
