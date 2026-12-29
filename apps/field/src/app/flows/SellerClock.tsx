import { type ReactNode, useMemo } from "react";

import { useTick } from "../../ui/field";
import { WaitMeter } from "../../work/visits";
import { useWork } from "../useWork";

/** How long the buyer has waited for the seller, also when the clock of the phone is moved. */
export function SellerClock(props: {
  readonly sinceMs: number;
  readonly children: (waitedMs: number) => ReactNode;
}) {
  const { phone, clock } = useWork();
  const { sinceMs } = props;
  const read = useMemo(() => {
    const meter = new WaitMeter(sinceMs, clock.nowMs(), phone.elapsedMs);
    return () => meter.read();
  }, [sinceMs, clock, phone]);
  return <>{props.children(useTick(read, 1_000))}</>;
}
