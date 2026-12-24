/** Every call rejects with ApiFailure. The session itself never reaches this side. */
export interface SignInPort {
  /** Platform staff also need a code. Without one, a right password has it sent to their phone. */
  withPassword: (
    input: { email: string; password: string; code?: string },
    key: string,
  ) => Promise<"signedIn" | "codeNeeded">;
  requestCode: (phone: string, key: string) => Promise<{ validForSeconds: number }>;
  /** Platform staff cannot sign in with a code alone. */
  withCode: (
    input: { phone: string; code: string },
    key: string,
  ) => Promise<"signedIn" | "passwordNeeded">;
}
