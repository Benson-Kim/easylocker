"use client";

import { PayOnDelivery } from "../pay-on-delivery/PayOnDelivery";
import { Permitted } from "./Permitted";
import { useWorkspace } from "./WorkspaceContext";

export function PayOnDeliveryPage() {
  const { payOnDelivery, online, tillHref, onSynced } = useWorkspace();
  return (
    <Permitted page="payOnDelivery">
      <PayOnDelivery port={payOnDelivery} online={online} tillHref={tillHref} onLoaded={onSynced} />
    </Permitted>
  );
}
