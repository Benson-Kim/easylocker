"use client";

import { Label } from "../label/Label";
import { Permitted } from "./Permitted";
import { useWorkspace } from "./WorkspaceContext";

export function LabelPage({ parcelId }: { parcelId: string }) {
  const { label, online } = useWorkspace();
  return (
    <Permitted page="parcels">
      <Label key={parcelId} port={label} parcelId={parcelId} online={online} />
    </Permitted>
  );
}
