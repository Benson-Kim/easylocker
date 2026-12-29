import { spawnSync } from "node:child_process";
import {
  appendFileSync,
  copyFileSync,
  mkdirSync,
  mkdtempSync,
  readFileSync,
  rmSync,
  writeFileSync,
} from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

import { afterEach, beforeEach, expect, test } from "vitest";

const SCRIPT = fileURLToPath(new URL("../scripts/contracts.mjs", import.meta.url));
const EXPORTER = fileURLToPath(new URL("../../../apps/api/app/export_openapi.py", import.meta.url));

const apiWith = (responseField: string) => `
from fastapi import FastAPI
from pydantic import BaseModel

class Locker(BaseModel):
    ${responseField}

app = FastAPI()

@app.get("/lockers/one")
def one() -> Locker: ...
`;

let folder: string;
let api: string;
let contracts: string;

const run = (mode: string) =>
  spawnSync(process.execPath, [SCRIPT, mode, "--api", api, "--package", contracts], {
    encoding: "utf8",
  });
const serve = (responseField: string) =>
  writeFileSync(join(api, "app/main.py"), apiWith(responseField));

beforeEach(() => {
  folder = mkdtempSync(join(tmpdir(), "contracts-test-"));
  api = join(folder, "api");
  contracts = join(folder, "contracts");
  mkdirSync(join(api, "app"), { recursive: true });
  writeFileSync(join(api, "app/__init__.py"), "");
  copyFileSync(EXPORTER, join(api, "app/export_openapi.py"));
  serve("door_count: int");
});

afterEach(() => rmSync(folder, { recursive: true, force: true }));

test("a changed response model fails the check until contracts are regenerated", () => {
  const typesFile = join(contracts, "src/generated/types.gen.ts");
  const written = run("write");
  expect(written.status, written.stderr).toBe(0);
  expect(readFileSync(typesFile, "utf8")).toContain("door_count: number");
  expect(readFileSync(typesFile, "utf8")).toContain('"GET /lockers/one": Locker;');
  expect(run("check").status).toBe(0);

  serve("door_count: str");
  const stale = run("check");
  expect(stale.status).toBe(1);
  expect(stale.stderr).toContain("openapi.json");
  expect(stale.stderr).toContain("types.gen.ts");
  expect(stale.stderr).toContain("make contracts");

  expect(run("write").status).toBe(0);
  expect(readFileSync(typesFile, "utf8")).toContain("door_count: string");

  appendFileSync(typesFile, "export type AddedByHand = string;\n");
  const edited = run("check");
  expect(edited.status).toBe(1);
  expect(edited.stderr).toContain("types.gen.ts");
  expect(edited.stderr).not.toContain("openapi.json");
}, 600_000);
