import { Changed } from "../../screens/changed";
import { MustStay } from "../../screens/stays";
import { useView, useWork } from "../useWork";

/** What our office did about parcels of this phone, on the first page. */
export function Changes(props: { readonly onParcel: (parcelId: string) => void }) {
  const { desk } = useWork();
  const { changes, mustStay } = useView();
  return (
    <>
      {[...mustStay].map((parcelId) => (
        <MustStay
          key={parcelId}
          number={desk.numberOf(parcelId)}
          onOpen={() => props.onParcel(parcelId)}
        />
      ))}
      {changes.map((change) => (
        <Changed
          key={change.parcelId}
          change={change}
          number={desk.numberOf(change.parcelId)}
          onRead={() => desk.readChange(change.parcelId)}
        />
      ))}
    </>
  );
}
