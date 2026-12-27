"use client";

import { Find } from "../find/Find";
import { StaffPage } from "./StaffPage";

export function FindPage() {
  return (
    <StaffPage page="parcels">
      {({ parcelList, lookingFor }) => (
        <Find key={lookingFor.turn} port={parcelList} asked={lookingFor.text} />
      )}
    </StaffPage>
  );
}
