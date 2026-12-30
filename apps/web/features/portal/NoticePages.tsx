"use client";

import "../../lib/i18n/people";

import { useRouter } from "next/navigation";
import { useMemo } from "react";

import { NOTICES_PATH } from "../../lib/navigation/staffPaths";
import { noticesAdapter } from "../notices/adapter";
import { NoticeList } from "../notices/NoticeList";
import { StaffPage } from "./StaffPage";
import type { Workspace } from "./WorkspaceContext";

function List({ api, isSeen }: Workspace & { isSeen: boolean }) {
  const router = useRouter();
  const port = useMemo(() => noticesAdapter(api), [api]);
  return (
    <NoticeList
      port={port}
      isSeen={isSeen}
      onSeen={(next) => router.replace(next ? `${NOTICES_PATH}?show=seen` : NOTICES_PATH)}
    />
  );
}

/** Opened from the home page. Whoever may see who works for us may see these. */
export function NoticesPage({ show }: { show: unknown }) {
  return (
    <StaffPage page="users">
      {(workspace) => <List {...workspace} isSeen={show === "seen"} />}
    </StaffPage>
  );
}
