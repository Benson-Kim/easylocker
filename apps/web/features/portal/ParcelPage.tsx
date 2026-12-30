"use client";

import { pages } from "../../lib/navigation/entries";
import { canOpen } from "../../lib/navigation/menu";
import { switches } from "../../lib/switches";
import { BuyerReport } from "../buyer-report/BuyerReport";
import { ParcelDetail } from "../parcel-detail/ParcelDetail";
import { buyerLinkHref, labelHref, likeHref } from "./model";
import { Permitted } from "./Permitted";
import { useWorkspace } from "./WorkspaceContext";

export function ParcelPage({
  parcelId,
  hasBuyerPages,
}: {
  parcelId: string;
  hasBuyerPages: boolean;
}) {
  const { parcelDetail, buyerReport, online, organisation } = useWorkspace();
  const { permissions } = organisation;
  const canBook = permissions.includes("parcels.book");
  return (
    <Permitted page="parcels">
      <ParcelDetail
        key={parcelId}
        port={parcelDetail}
        parcelId={parcelId}
        online={online}
        canKeepPlace={canBook}
        promisesRefund={switches.refundPromise}
        links={{
          ...(canBook ? { label: labelHref(parcelId) } : {}),
          ...(canBook && hasBuyerPages ? { buyer: buyerLinkHref(parcelId) } : {}),
          ...(canBook && organisation.status === "active" ? { another: likeHref(parcelId) } : {}),
          ...(canOpen("payOnDelivery", permissions) ? { payment: pages.payOnDelivery.path } : {}),
        }}
        extra={
          hasBuyerPages ? (
            <BuyerReport key={parcelId} port={buyerReport} parcelId={parcelId} />
          ) : null
        }
      />
    </Permitted>
  );
}
