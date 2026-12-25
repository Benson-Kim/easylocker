/** Brings something that has just appeared into view and starts reading from it. */
export function moveTo(element: HTMLElement | null | undefined): void {
  if (!element) return;
  element.scrollIntoView({ block: "center" });
  element.focus({ preventScroll: true });
}
