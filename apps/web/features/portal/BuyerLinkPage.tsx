"use client";

import { BuyerLinkMaker } from "../buyer-link/BuyerLink";
import { Permitted } from "./Permitted";
import { useWorkspace } from "./WorkspaceContext";

export function BuyerLinkPage({ parcelId }: { parcelId: string }) {
  const { buyerLink, online } = useWorkspace();
  return (
    <Permitted page="book">
      <BuyerLinkMaker key={parcelId} port={buyerLink} parcelId={parcelId} online={online} />
    </Permitted>
  );
}
