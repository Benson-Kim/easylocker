"use client";

import { ParcelDetail } from "../parcel-detail/ParcelDetail";
import { likeHref } from "./model";
import { Permitted } from "./Permitted";
import { useWorkspace } from "./WorkspaceContext";

export function ParcelPage({ parcelId }: { parcelId: string }) {
  const { parcelDetail, online, organisation } = useWorkspace();
  const canBook = organisation.permissions.includes("parcels.book");
  return (
    <Permitted page="parcels">
      <ParcelDetail
        key={parcelId}
        port={parcelDetail}
        parcelId={parcelId}
        online={online}
        canKeepPlace={canBook}
        links={canBook && organisation.status === "active" ? { another: likeHref(parcelId) } : {}}
      />
    </Permitted>
  );
}
