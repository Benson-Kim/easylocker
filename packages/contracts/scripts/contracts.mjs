import { execFileSync } from "node:child_process";
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import process from "node:process";
import { fileURLToPath, URL } from "node:url";
import { parseArgs } from "node:util";

import { generateApi } from "swagger-typescript-api";

const REPOSITORY = fileURLToPath(new URL("../../../", import.meta.url));
const DOCUMENT = "openapi.json";
const TYPES = "src/generated/types.gen.ts";
const REFUSALS = "src/generated/refusals.gen.ts";
const ARTEFACTS = [DOCUMENT, TYPES, REFUSALS];
const PYTHON = join(REPOSITORY, ".venv/bin/python");

async function generate(apiFolder, target) {
  const document = join(target, DOCUMENT);
  execFileSync(
    PYTHON,
    ["-m", "app.export_openapi", resolve(document)],
    { cwd: apiFolder, stdio: ["ignore", "inherit", "inherit"] },
  );
  const answers = [];
  const questions = [];
  const { files } = await generateApi({
    input: document,
    output: false,
    generateClient: false,
    generateRouteTypes: true,
    enumStyle: "union",
    silent: true,
    hooks: {
      onCreateRoute({ request, response }) {
        const path = request.path.replace(/\$\{(\w+)\}/g, "{$1}");
        const address = `${request.method.toUpperCase()} ${path}`;
        answers.push(`  "${address}": ${response.type};`);
        const { type } = request.payload ?? {};
        if (type) questions.push(`  "${address}": ${type};`);
      },
    },
  });
  if (files.length !== 1) throw new Error(`expected one types file, got ${files.length}`);
  mkdirSync(dirname(join(target, TYPES)), { recursive: true });
  const byAddress = (name, types) =>
    `\nexport interface ${name} {\n${types.sort().join("\n")}\n}\n`;
  const text =
    files[0].fileContent + byAddress("Answers", answers) + byAddress("Questions", questions);
  writeFileSync(join(target, TYPES), text);
  const script = fileURLToPath(new URL("refusals.py", import.meta.url));
  const codes = execFileSync(PYTHON, [script, join(apiFolder, "app")], { encoding: "utf8" });
  const union = codes.split("\n").map((code) => `  | "${code}"`);
  writeFileSync(
    join(target, REFUSALS),
    `/** Read from the server's source. Do not edit. */\nexport type RefusalCode =\n${union.join("\n")};\n`,
  );
}

function read(folder, name) {
  const path = join(folder, name);
  return existsSync(path) ? readFileSync(path, "utf8") : null;
}

function write(fresh, committed) {
  for (const name of ARTEFACTS) {
    const path = join(committed, name);
    mkdirSync(dirname(path), { recursive: true });
    writeFileSync(path, readFileSync(join(fresh, name)));
  }
  process.stdout.write(`contracts written: ${ARTEFACTS.join(", ")}\n`);
}

function check(fresh, committed) {
  const stale = ARTEFACTS.filter((name) => read(fresh, name) !== read(committed, name));
  if (stale.length === 0) {
    process.stdout.write("contracts are up to date\n");
    return;
  }
  process.stderr.write(
    `contracts are out of date with the API: ${stale.map((name) => join(committed, name)).join(", ")}\n` +
      "Run `make contracts` and commit the result.\n",
  );
  process.exitCode = 1;
}

const MODES = { write, check };

const { positionals, values } = parseArgs({
  allowPositionals: true,
  options: {
    api: { type: "string", default: join(REPOSITORY, "apps/api") },
    package: { type: "string", default: join(REPOSITORY, "packages/contracts") },
  },
});
const run = Object.hasOwn(MODES, positionals[0] ?? "") ? MODES[positionals[0]] : null;

if (!run) {
  process.stderr.write("usage: contracts.mjs write|check [--api FOLDER] [--package FOLDER]\n");
  process.exitCode = 2;
} else {
  const fresh = mkdtempSync(join(tmpdir(), "contracts-"));
  try {
    await generate(values.api, fresh);
    run(fresh, values.package);
  } finally {
    rmSync(fresh, { recursive: true, force: true });
  }
}
