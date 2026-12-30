"use client";

import { Returns } from "../returns/Returns";
import { Permitted } from "./Permitted";
import { useWorkspace } from "./WorkspaceContext";

export function ReturnsPage() {
  const { returns, online, onSynced } = useWorkspace();
  return (
    <Permitted page="returns">
      <Returns port={returns} online={online} onLoaded={onSynced} />
    </Permitted>
  );
}
