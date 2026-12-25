"use client";

import { useEffect, useRef } from "react";

const properties = { nav: "--el-bar-nav", action: "--el-bar-action" } as const;

/**
 * Publishes how tall a bar at the bottom of the screen really is, however its words wrap, so the
 * page can keep whatever has focus above it.
 */
export function useBarHeight<Bar extends HTMLElement>(name: keyof typeof properties) {
  const bar = useRef<Bar>(null);
  useEffect(() => {
    const element = bar.current;
    if (!element) return;
    const { style } = document.documentElement;
    const property = properties[name];
    const measure = () => style.setProperty(property, `${element.offsetHeight}px`);
    measure();
    const observer = new ResizeObserver(measure);
    observer.observe(element);
    return () => {
      observer.disconnect();
      style.removeProperty(property);
    };
  }, [name]);
  return bar;
}
