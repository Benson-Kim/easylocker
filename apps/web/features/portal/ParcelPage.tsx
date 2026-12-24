"use client";

import { ParcelDetail } from "../parcel-detail/ParcelDetail";
import { Permitted } from "./Permitted";
import { useWorkspace } from "./WorkspaceContext";

export function ParcelPage({ parcelId }: { parcelId: string }) {
  const { parcelDetail, online } = useWorkspace();
  return (
    <Permitted page="parcels">
      <ParcelDetail key={parcelId} port={parcelDetail} parcelId={parcelId} online={online} />
    </Permitted>
  );
}
