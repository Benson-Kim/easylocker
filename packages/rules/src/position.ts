import { requireInteger } from "./checks";
import { InvalidRuleInputError } from "./errors";

const DOMAIN = "easylocker/position/v1";
const SALT = /^[0-9a-f]{32}$/;

/** The salt is 16 random bytes, new for every event. It is deleted together with the position. */
export interface SaltedPosition {
  readonly latE7: number;
  readonly lonE7: number;
  readonly accuracyM: number;
  readonly salt: string;
}

/** What is hashed with SHA-256, as UTF-8. The signed event holds only that hash in lower-case hexadecimal. */
export function positionText({ latE7, lonE7, accuracyM, salt }: SaltedPosition): string {
  requireInteger(latE7, -900_000_000, 900_000_000);
  requireInteger(lonE7, -1_800_000_000, 1_800_000_000);
  requireInteger(accuracyM);
  if (typeof salt !== "string" || !SALT.test(salt)) {
    throw new InvalidRuleInputError("a salt is 16 bytes in lower-case hexadecimal");
  }
  const whole = [accuracyM, latE7, lonE7].map((value) => (Object.is(value, -0) ? 0 : value));
  return `${DOMAIN}\n{"accuracy_m":${whole[0]},"lat_e7":${whole[1]},"lon_e7":${whole[2]},"salt":"${salt}"}`;
}
