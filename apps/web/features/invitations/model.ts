import { STAFF_ROLES } from "../../lib/navigation/roles";

const SHORTEST = 12;
const LONGEST = 128;
const FEWEST_DIFFERENT = 5;
const EMAIL = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;

/** Our own people sign in with a password and a code, so they need a password before they start. */
export const needsPassword = (role: string): boolean => STAFF_ROLES.some((one) => one === role);

export const isEmail = (text: string): boolean => EMAIL.test(text.trim());

export type PasswordProblem = "length" | "same" | "email";

/** What the server would refuse, said while it is typed. */
export function passwordProblem(password: string, email: string): PasswordProblem | null {
  if (password.length < SHORTEST || password.length > LONGEST) return "length";
  if (new Set(password).size < FEWEST_DIFFERENT) return "same";
  const [name = ""] = email.trim().toLowerCase().split("@");
  return name.length > 2 && password.toLowerCase().includes(name) ? "email" : null;
}
