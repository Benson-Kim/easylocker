"use client";

import { useEffect, useRef } from "react";

/** For a page that replaces another without a new address: goes to its top and says its title. */
export function useArrival() {
  const heading = useRef<HTMLHeadingElement>(null);
  useEffect(() => {
    window.scrollTo(0, 0);
    heading.current?.focus({ preventScroll: true });
  }, []);
  return heading;
}
