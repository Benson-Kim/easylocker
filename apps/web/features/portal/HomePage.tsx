"use client";

import { ToolOutlined } from "@ant-design/icons";
import dynamic from "next/dynamic";
import { useRouter } from "next/navigation";
import { useEffect } from "react";

import { StateMessage } from "../../components/StateMessage";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { closedPages, pages } from "../../lib/navigation/entries";
import { canOpen, isOurStaff, menuFor } from "../../lib/navigation/menu";
import { SellerHome } from "../seller-home/SellerHome";
import { Permitted } from "./Permitted";
import { useWorkspace } from "./WorkspaceContext";

/** Kept out of the first download, because it is for riders and people at a shop. */
const WithMePage = dynamic(() => import("./WithMePage").then((one) => one.WithMePage));

/**
 * Where everyone lands. Whoever carries or keeps parcels starts with what we wrote down as theirs. Administrators and operations start with what needs a person now, and
 * whoever has neither that nor a home of their own with the first page of their menu. Some roles
 * have no page at all yet, and hear that instead of being refused a page that they never asked for.
 */
export function HomePage() {
  const router = useRouter();
  const { t } = useLanguage();
  const { organisation, outbox, online, sellerHome, onSynced } = useWorkspace();
  const { permissions, status } = organisation;
  const isSeller = canOpen("home", permissions);
  const mine = menuFor(permissions, closedPages).all;
  const first = mine.find((page) => page === "dashboard") ?? mine[0];
  const keepsParcels = permissions.includes("devices.pair") && !isOurStaff(permissions);
  const elsewhere = !isSeller && !keepsParcels && first ? pages[first].path : null;
  useEffect(() => {
    if (elsewhere) router.replace(elsewhere);
  }, [router, elsewhere]);
  if (elsewhere) return null;
  if (!isSeller && keepsParcels) return <WithMePage />;
  if (!isSeller) {
    return (
      <StateMessage Icon={ToolOutlined} title={t("home.nothing.title")}>
        <p>{t("home.nothing.body")}</p>
      </StateMessage>
    );
  }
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
