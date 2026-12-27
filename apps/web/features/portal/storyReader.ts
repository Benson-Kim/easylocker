import type { StoryReader } from "../staff-parcel/adapter";

/** Which parts of a parcel's story this person may ask the server for. */
export const storyReader = (permissions: readonly string[]): StoryReader => ({
  seesCodes: permissions.includes("access_grants.manage"),
  seesProblems: permissions.includes("custody_exceptions.read"),
});
