import { Changed } from "../../screens/changed";
import { useView, useWork } from "../useWork";

export function Changes() {
  const { desk } = useWork();
  return useView().changes.map((change) => (
    <Changed
      key={change.parcelId}
      change={change}
      number={desk.numberOf(change.parcelId)}
      onRead={() => desk.readChange(change.parcelId)}
    />
  ));
}
