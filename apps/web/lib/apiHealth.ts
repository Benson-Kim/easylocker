import type { Health } from "@easylocker/contracts";

export function isApiLive(health: Health.LiveHealthLiveGet.ResponseBody): boolean {
  return health.status === "ok";
}
