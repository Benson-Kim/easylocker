"use client";

import { pages } from "../../lib/navigation/entries";
import { signInHref } from "../../lib/navigation/returnPath";
import { Team } from "../team/Team";
import { Permitted } from "./Permitted";
import { useWorkspace } from "./WorkspaceContext";

export function TeamPage() {
  const { organisation, team, personId, online, onSynced, reloadSession } = useWorkspace();
  return (
    <Permitted page="team">
      <Team
        port={team}
        online={online}
        personId={personId}
        organisationName={organisation.name}
        canManage={organisation.permissions.includes("users.manage")}
        signInHref={signInHref(pages.team.path)}
        onOwnRoleChanged={reloadSession}
        onLoaded={onSynced}
      />
    </Permitted>
  );
}
