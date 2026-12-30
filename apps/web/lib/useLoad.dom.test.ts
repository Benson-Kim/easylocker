// @vitest-environment happy-dom
import { act, cleanup, renderHook, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, test, vi } from "vitest";

import { lost, refused } from "./testing/page";
import { useLoad } from "./useLoad";

afterEach(cleanup);

describe("reading again what is on the screen", () => {
  const readTwice = async (failure: Error) => {
    const load = vi.fn(async () => "first");
    const { result } = renderHook(() => useLoad(load));
    await waitFor(() => expect(result.current.state).toEqual({ kind: "ready", value: "first" }));
    load.mockRejectedValueOnce(failure);
    act(() => result.current.reload());
    await waitFor(() => expect(load).toHaveBeenCalledTimes(2));
    await waitFor(() => expect(result.current.isLoading).toBe(false));
    return result.current.state;
  };

  test.each([
    ["no network", lost()],
    ["a server that is unwell", refused(503, "unavailable")],
    ["a server that is too slow", refused(504, "upstream_timeout")],
    ["too many requests", refused(429, "too_many_requests")],
  ])("%s takes nothing away", async (_, failure) => {
    expect(await readTwice(failure)).toEqual({
      kind: "ready",
      value: "first",
      isRefreshFailed: true,
    });
  });

  test.each([
    [401, "signedOut"],
    [403, "noPermission"],
    [404, "notFound"],
  ])("%d does, because it may no longer be seen", async (status, kind) => {
    expect(await readTwice(refused(status, "forbidden"))).toMatchObject({
      kind: "failed",
      failure: { kind },
    });
  });
});
