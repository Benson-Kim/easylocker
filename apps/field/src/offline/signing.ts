import { OfflineError } from "./errors";

const ATTEMPTS = 3;

/**
 * Some phone chips now and then return a wrong signature, and the next try is usually right. So
 * nothing signed is used before it was checked in software.
 */
export async function signedProperly<Message>(
  sign: () => Promise<Message>,
  isGenuine: (message: Message) => boolean,
): Promise<Message> {
  for (let attempt = 1; attempt <= ATTEMPTS; attempt += 1) {
    const message = await sign().catch(nullWhenBadlySigned);
    if (message !== null && isGenuine(message)) return message;
  }
  throw new OfflineError("SIGNING_FAILED", `no good signature in ${ATTEMPTS} attempts`);
}

function nullWhenBadlySigned(error: unknown): null {
  if (error instanceof OfflineError && error.code === "SIGNING_FAILED") return null;
  throw error;
}
