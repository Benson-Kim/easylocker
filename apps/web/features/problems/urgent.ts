import type { StaffApi } from "../../lib/api/staffApi";

/** Somebody waits for a call within minutes. The server passes a silent rider up by itself. */
const URGENT = [
  { status: "open", kind: "rider_silent" },
  { status: "escalated", kind: "rider_silent" },
  { status: "open", kind: "code_locked" },
] as const;

const timeOf = ({ due_at, created_at }: { due_at: string | null; created_at: string }) =>
  Date.parse(due_at ?? created_at);

/** One page of what cannot wait for its turn in a list with the oldest first. */
export async function urgentProblems(staff: StaffApi, limit: number, signal: AbortSignal) {
  const pages = await Promise.all(
    URGENT.map((wanted) => staff.problems({ ...wanted, sort: "oldest", limit }, signal)),
  );
  return {
    as_of: pages.map(({ as_of }) => as_of).sort()[0] ?? "",
    items: pages.flatMap(({ items }) => items).sort((a, b) => timeOf(a) - timeOf(b)),
    next_cursor: pages.map(({ next_cursor }) => next_cursor).find(Boolean) ?? null,
  };
}
