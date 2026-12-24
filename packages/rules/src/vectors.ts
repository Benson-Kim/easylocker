import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

export interface VectorFile<Case> {
  description: string;
  cases: Case[];
}

const vectorDir = new URL("../vectors/", import.meta.url);

export function loadVector<Case>(name: string): VectorFile<Case> {
  const path = fileURLToPath(new URL(`${name}.json`, vectorDir));
  return JSON.parse(readFileSync(path, "utf8")) as VectorFile<Case>;
}
