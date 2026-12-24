import type { ApiProblem } from "@easylocker/contracts";

export function problemNotice({ message, reference }: ApiProblem): string {
  return reference ? `${message} Reference: ${reference}` : message;
}
