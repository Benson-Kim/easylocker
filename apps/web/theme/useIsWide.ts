"use client";

import { useSyncExternalStore } from "react";

import { wideMediaQuery } from "./cssVariables";

function subscribe(onChange: () => void): () => void {
  const query = window.matchMedia(wideMediaQuery);
  query.addEventListener("change", onChange);
  return () => query.removeEventListener("change", onChange);
}

const readClient = () => window.matchMedia(wideMediaQuery).matches;
const readServer = () => false;

/** The server renders the phone layout, so slow phones never receive the wide one. */
export function useIsWide(): boolean {
  return useSyncExternalStore(subscribe, readClient, readServer);
}
