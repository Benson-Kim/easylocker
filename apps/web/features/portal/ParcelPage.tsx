"use client";

import { pages, WITH_ME_PATH } from "../../lib/navigation/entries";
import { canOpen, isOurStaff } from "../../lib/navigation/menu";
import { switches } from "../../lib/switches";
import { ParcelDetail } from "../parcel-detail/ParcelDetail";
import { labelHref, likeHref } from "./model";
import { Permitted } from "./Permitted";
import { StaffParcelPage } from "./StaffParcelPage";
import { useWorkspace } from "./WorkspaceContext";

export interface ParcelPageProps {
  parcelId: string;
  /** An approval that waits to be used, for our own staff. */
  approvalId?: string | null;
}

export function ParcelPage({ parcelId, approvalId = null }: ParcelPageProps) {
  const { parcelDetail, online, organisation } = useWorkspace();
  const { permissions } = organisation;
  const canBook = permissions.includes("parcels.book");
  if (isOurStaff(permissions)) {
    return <StaffParcelPage parcelId={parcelId} approvalId={approvalId} />;
  }
  return (
    <Permitted page="parcels">
      <ParcelDetail
        key={parcelId}
        port={parcelDetail}
        parcelId={parcelId}
        online={online}
        canKeepPlace={canBook}
        canDeny={permissions.includes("parcels.return")}
        promisesRefund={switches.refundPromise}
        links={{
          ...(canBook ? { label: labelHref(parcelId), withMe: WITH_ME_PATH } : {}),
          ...(canBook && organisation.status === "active" ? { another: likeHref(parcelId) } : {}),
          ...(canOpen("payOnDelivery", permissions) ? { payment: pages.payOnDelivery.path } : {}),
        }}
      />
    </Permitted>
  );
}
