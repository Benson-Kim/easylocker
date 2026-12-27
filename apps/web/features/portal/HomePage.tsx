"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";

import { closedPages, pages } from "../../lib/navigation/entries";
import { canOpen, menuFor } from "../../lib/navigation/menu";
import { SellerHome } from "../seller-home/SellerHome";
import { Permitted } from "./Permitted";
import { useWorkspace } from "./WorkspaceContext";

/** Where everyone lands. Whoever has no home of their own goes to their first page instead. */
export function HomePage() {
  const router = useRouter();
  const { organisation, outbox, online, sellerHome, onSynced } = useWorkspace();
  const { permissions, status } = organisation;
  const isSeller = canOpen("home", permissions);
  const [first] = menuFor(permissions, closedPages).all;
  const elsewhere = !isSeller && first ? pages[first].path : null;
  useEffect(() => {
    if (elsewhere) router.replace(elsewhere);
  }, [router, elsewhere]);
  if (elsewhere) return null;
  return (
    <Permitted page="home">
      <SellerHome
        port={sellerHome}
        online={online}
        drafts={outbox.drafts.length}
        seller={{
          status,
          canBook: permissions.includes("parcels.book"),
          isAdministrator: permissions.includes("organisations.update"),
          registrationHref: "/registration",
        }}
        onLoaded={onSynced}
      />
    </Permitted>
  );
}
