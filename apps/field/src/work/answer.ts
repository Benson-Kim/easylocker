/** What came back when the app asked for something. Each one looks different on a screen. */
export type Answer<Value> =
  | { readonly state: "OK"; readonly value: Value; readonly asOfMs: number }
  /** The server has no such operation yet. The app says so and shows nothing in its place. */
  | { readonly state: "NOT_AVAILABLE" }
  | { readonly state: "NO_NETWORK" }
  /** Asked, and nothing came back, so nobody can say whether it was done. */
  | { readonly state: "UNKNOWN" }
  | { readonly state: "REFUSED"; readonly code: string; readonly reference: string | null }
  | { readonly state: "FAILED"; readonly reference: string | null };

export type Failure = Exclude<Answer<never>, { readonly state: "OK" }>;

export const NOT_AVAILABLE = { state: "NOT_AVAILABLE" } as const;

export function answered<Value>(value: Value, asOfMs: number): Answer<Value> {
  return { state: "OK", value, asOfMs };
}
