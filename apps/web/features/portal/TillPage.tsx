"use client";

import { pages, TILL_PATH } from "../../lib/navigation/entries";
import { signInHref } from "../../lib/navigation/returnPath";
import { TillForm } from "../till/TillForm";
import { Permitted } from "./Permitted";
import { useWorkspace } from "./WorkspaceContext";

export function TillPage() {
  const { organisation, till, online } = useWorkspace();
  return (
    <Permitted page="organisation">
      <TillForm
        port={till}
        online={online}
        organisationName={organisation.name}
        signInHref={signInHref(TILL_PATH)}
        bookHref={organisation.status === "active" ? pages.book.path : null}
      />
    </Permitted>
  );
}
