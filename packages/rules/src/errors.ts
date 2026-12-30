/** The caller broke a rule's contract. The message never contains the offending value. */
export class InvalidRuleInputError extends Error {
  override readonly name = "InvalidRuleInputError";
}
