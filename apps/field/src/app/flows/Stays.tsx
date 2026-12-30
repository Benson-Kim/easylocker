import { type ReactNode, useEffect } from "react";

import { StaysWithYou } from "../../screens/stays";
import { useView, useWork } from "../useWork";

/**
 * In front of a page about one parcel. It comes up in the middle of a hand-over too, but not once
 * the code was right: then the parcel is on record with somebody else, and that has to be finished.
 */
export function UnlessItStays(props: {
  readonly parcelId: string;
  /** What was begun and cannot be finished now. */
  readonly onStop?: (parcelId: string) => unknown;
  readonly children: ReactNode;
}) {
  const { parcelId, onStop } = props;
  const { desk, go } = useWork();
  const stays = useView().mustStay.has(parcelId);
  useEffect(() => {
    if (stays) void onStop?.(parcelId);
  }, [stays, onStop, parcelId]);
  if (!stays) return props.children;
  return (
    <StaysWithYou
      number={desk.numberOf(parcelId)}
      onPolice={() => go.open({ name: "help", kind: "WANTS_PARCEL" })}
      onBack={go.back}
    />
  );
}
