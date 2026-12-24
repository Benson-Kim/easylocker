export function describeEnvironment(nodeEnv: string | undefined): string {
  return nodeEnv === "production" ? "Production" : "Development build";
}
