"use client";

import { TeamView } from "./TeamView";
import { type TeamOptions, useTeam } from "./useTeam";

export function Team(options: TeamOptions) {
  return <TeamView {...useTeam(options)} />;
}
