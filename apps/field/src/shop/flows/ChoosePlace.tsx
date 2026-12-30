import { useCallback, useEffect, useState } from "react";

import type { Clock } from "../../offline/ports";
import { PickPlace } from "../../screens/shop/people";
import type { ApiClient } from "../../server/apiClient";
import { type Place, placesOf } from "../../server/places";
import type { Answer } from "../../work/answer";

/** Before a shop's phone is paired: which of the shops of this person it will speak for. */
export function ChoosePlace(props: {
  readonly api: ApiClient;
  readonly clock: Clock;
  readonly onChosen: (place: Place) => Promise<void>;
  readonly onOther: () => Promise<void>;
}) {
  const { api, clock } = props;
  const [places, setPlaces] = useState<Answer<readonly Place[]> | null>(null);
  const load = useCallback(async () => {
    setPlaces(null);
    setPlaces(await placesOf(api, clock.nowMs()));
  }, [api, clock]);
  useEffect(() => void load(), [load]);
  return (
    <PickPlace places={places} onChosen={props.onChosen} onRetry={load} onOther={props.onOther} />
  );
}
