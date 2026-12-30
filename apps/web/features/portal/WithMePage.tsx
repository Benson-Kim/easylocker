"use client";

import "../../lib/i18n/staff";
import "../../lib/i18n/withMe";

import { useMemo } from "react";

import { ButtonLink } from "../../components/ButtonLink";
import { StaffProvider } from "../../components/staff/StaffContext";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { closedPages, pages } from "../../lib/navigation/entries";
import { menuFor } from "../../lib/navigation/menu";
import { withMeAdapter } from "../with-me/adapter";
import { WithMe } from "../with-me/WithMe";
import { useWorkspace } from "./WorkspaceContext";

/** For anyone who is signed in, because whoever has a parcel may have no other page here. */
export function WithMePage() {
  const { t } = useLanguage();
  const { api, personId, organisation, online, onSynced, reloadSession } = useWorkspace();
  const { permissions } = organisation;
  const port = useMemo(() => withMeAdapter(api), [api]);
  const person = useMemo(
    () => ({ personId, permissions, online, onLoaded: onSynced, onRightsLost: reloadSession }),
    [personId, permissions, online, onSynced, reloadSession],
  );
  const next = menuFor(permissions, closedPages).all[0];
  return (
    <StaffProvider value={person}>
      <WithMe
        port={port}
        action={
          next ? (
            <ButtonLink href={pages[next].path}>
              {t("withMe.places", { page: t(pages[next].label) })}
            </ButtonLink>
          ) : undefined
        }
      />
    </StaffProvider>
  );
}
