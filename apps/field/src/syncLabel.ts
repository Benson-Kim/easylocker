export function syncLabel(unsyncedEvents: number): string {
  if (unsyncedEvents === 0) return "All events synced";
  return unsyncedEvents === 1
    ? "1 event waiting to sync"
    : `${unsyncedEvents} events waiting to sync`;
}
