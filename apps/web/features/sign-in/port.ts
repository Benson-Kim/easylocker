/** Every call rejects with ApiFailure. The session itself never reaches this side. */
export interface SignInPort {
  withPassword: (input: { email: string; password: string }, key: string) => Promise<unknown>;
  requestCode: (phone: string, key: string) => Promise<{ validForSeconds: number }>;
  withCode: (input: { phone: string; code: string }, key: string) => Promise<unknown>;
}
