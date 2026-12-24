import { expect, test } from "vitest";

import { syncLabel } from "./syncLabel";

test("describes the unsynced queue", () => {
  expect(syncLabel(0)).toBe("All events synced");
  expect(syncLabel(1)).toBe("1 event waiting to sync");
  expect(syncLabel(4)).toBe("4 events waiting to sync");
});
