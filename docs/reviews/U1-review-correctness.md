# U1 review: correctness (CI and supply chain)

Commit `d1db1ba` on `feat/p04-ci`, reviewed in `worktrees/u1`, by running it. Machine: Python 3.10, Node 22.14.0, no Docker, no Postgres touched. Nothing was committed, nothing pushed. The worktree `git status` was clean before and after. The only thing written outside scratch space is this file.

The workflows have never run on GitHub, and I could not run them there either. Everything about the runner below is read from the YAML, checked against public action manifests and registries, or reproduced locally.

## Verdict: merge after fixes

The scripts, the secret scan, the pin check, the stable-version check and the lockfile for the CI tools all work and fail when they should. There are three things to fix before the first real run:

1. The Node audit fails today, so the `audit` job will be red on its first run. The fix the hand-over note proposes makes the audit green by breaking `@expo/fingerprint` (High 1).
2. The unit's own script tests are not in `make check` and only run in one CI job (Medium 1).
3. A few smaller gaps (see Medium and Low).

## High

### H1. The `minimatch` override in the hand-over note clears the audit by deleting the package. Expo then cannot start.
Files: `package.json` (needs the change), `package-lock.json:7918` (the `node_modules/minimatch` entry). `Makefile:72` (`npm audit`) fails on it.

The audit failure is confirmed. In the worktree, `make audit` runs the stable-version check (pass), then `pip-audit` on `requirements/dev.txt` ("No known vulnerabilities found"), then `npm audit`, which exits 1:

```
minimatch 7.0.0 - 11.0.7   moderate  GHSA-g3hv-75wg-m249, GHSA-c859-jr93-m5j4
node_modules/minimatch (10.2.6) <- @expo/fingerprint@0.22.0 <- expo@58.1.5 (apps/field)
3 moderate severity vulnerabilities
make: *** [Makefile:72: audit] Error 1
```

The only vulnerable copy is the hoisted `minimatch` 10.2.6 that `@expo/fingerprint` uses. The copies under eslint and typescript-eslint are already 11.0.22.

I tried the hand-over note's fix in a scratch copy: `"overrides": {"@expo/fingerprint": {"minimatch": "11.0.22"}}`, delete the `node_modules/minimatch` lock entry, run `npm install --package-lock-only`.
- `npm audit` reports 0 vulnerabilities.
- But the lockfile now has no `minimatch` for `@expo/fingerprint` at all. Only the eslint-nested copies remain.
- After `npm ci`, `cd node_modules/@expo/fingerprint && node -e 'require.resolve("minimatch")'` gives `MODULE_NOT_FOUND`.
- `@expo/fingerprint/build/utils/Path.js:59` does `require("minimatch")`, so anything that fingerprints an Expo project would crash at run time.
- Audit is green because the vulnerable package is gone, not because it was upgraded.
- A full `npm install` with the same override and entry deleted gives the same broken tree. A root `"minimatch": "11.0.22"` override alone does too.
- `npm ci` and the audit stay quiet about this, and CI never runs Expo, so nothing would catch it.

A fix that works, tested in scratch with a full `npm install --ignore-scripts`, then `npm ci`:
1. Add `"minimatch": "11.0.22"` to the root `devDependencies`. It is a stable, exact version, so the stable-version check accepts it.
2. Add `"overrides": {"@expo/fingerprint": {"minimatch": "$minimatch"}}` to the root `package.json`.
3. Run `npm install --package-lock-only` (or a plain `npm install --ignore-scripts`) so npm rewrites the lock.

Result:
- The lockfile diff is one version change, `node_modules/minimatch` 10.2.6 to 11.0.22. The three nested 11.0.22 copies under eslint and typescript-eslint are deduped away. Nothing else moves.
- `npm audit`: found 0 vulnerabilities.
- `npm ls minimatch` shows `@expo/fingerprint@0.22.0 overridden -> minimatch@11.0.22 deduped`.
- From inside `@expo/fingerprint`, `require("minimatch")` resolves to 11.0.22. `new Minimatch(pattern, {dot, matchBase}).match(...)` works. That is the only API `@expo/fingerprint` uses (`Path.js:39,44`).

Is the override safe for dependants? Reasonably, but not proven for Expo itself:
- The 10.x and 11.x APIs I exercised are the same (`Minimatch` class, `minimatch()` function). Node engines for 11.0.22 are `20 || >=22`, which fits Node 22.
- It is a major-version jump past what `@expo/fingerprint` declares (`^10.2.6`), so Expo's own test suite has not exercised it. I did not run Expo, Metro or `expo-fingerprint` against it. Treat it as an accepted risk until U-field work runs the Expo CLI.
- Nothing else in the tree uses 10.x (eslint, `@eslint/config-array` and typescript-estree already use 11.0.22 and `make check` passes with them).
- Remove the override when Expo ships a fixed `@expo/fingerprint`. Put a note in the runbook "When the audit fails" section.

This change is outside U1's owned paths (root `package.json` and the lockfile). The integrator has to decide who applies it, but the `audit` required check cannot go green without it.

## Medium

### M1. The unit's script tests are not in `make check`
`pytest.ini` has `testpaths` listing only `apps/*/tests` and `packages/rules/python/tests`, so `make check-py` never collects `.github/scripts/tests/`. I ran them directly:

```
.venv/bin/pytest .github/scripts/tests   ->  31 passed
```

CI runs them as a separate last step of the `check` job (`ci.yml:64`), so CI covers them but a developer running `make check` does not. They should be part of `make check`. Fix: add `.github/scripts/tests` to `testpaths` in `pytest.ini` (a line outside U1's owned paths) or add a line to `check-py`: `$(BIN)/pytest .github/scripts/tests`. Then drop `ci.yml:64`. They need `pyyaml` and `packaging`, which are in `requirements/dev.txt` (`packaging==26.4`, `pyyaml==6.0.5`) only as transitive packages. Add them to `requirements/dev.in` so the tests do not break when a parent drops them.

### M2. The tools lockfile is never audited, and `filelock` 4.1.0 in it has 12 advisories
`make audit` covers `requirements/dev.txt` only. I ran the runbook's manual command:

```
.make/dist/venv/bin/pip-audit --disable-pip --require-hashes -r .github/requirements/tools.txt
filelock 4.1.0  CVE-2026-144340 ... (12 rows, fixes 4.2.12 / 4.3.0)
```

The runbook says this is known and that the fixes need Python 3.11. That is documented honestly, and the tools only run inside CI on a pinned runner, so the risk is low. But it means the brief's "both audits" covers the app locks only. Fix: when the CI Python moves to 3.11 or later, regenerate `tools.txt` and add the audit line to `make audit`. I confirmed the regeneration command in the runbook reproduces the committed `tools.txt` exactly on 3.10.

### M3. `make install` / `make check` cannot be verified to work with Postgres in CI, and the `check` job's service containers go unused
`make up` (`ci.yml:62`) only opens a TCP socket to the URLs in the environment. It passes with settings I tested (`ENVIRONMENT=ci`, `DATABASE_URL`, `REDIS_URL`, no `.env`), but only against unreachable ports on my side. I did not connect to 5432, so "reachable on the runner" is read from the YAML only: `127.0.0.1:5432:5432` and `127.0.0.1:6379:6379` are valid mappings, the env points to `localhost`, and the health checks are valid. Today's tests (5 Python tests) do not use the database. The hand-over note also says unit rule 4 starts a cluster from `/usr/lib/postgresql/19/bin`, which the job does not install. Once DB tests exist they will fail in CI unless they accept `DATABASE_URL` or the job installs Postgres 19. Not a U1 defect today; a known follow-up.

## Low

### L1. `make workflows` is a heavy way to install pre-commit (`docs/runbooks/repo.md`, "Pre-commit hooks")
It runs the pin check and actionlint just to install the tools venv. It works, and `pre-commit 4.6.2` is there afterwards. A target `make tools` that depends on `$(TOOLS_READY)` would say what it does. I did not run `pre-commit install`, because it writes into the `.git` shared by every worktree. I did run `pre-commit validate-config` (ok). I did not run the hooks end to end, because they rewrite files.

### L2. `tsconfig.tsbuildinfo` is tracked (`apps/web/tsconfig.tsbuildinfo`)
Raised by the hand-over note too. After `make check` and the web build here, `git status` stayed clean, so I could not reproduce the rewrite. It still should not be tracked. Fix: `git rm --cached` and add it to `.gitignore`.

### L3. The pin check is stricter than the brief
`# v7` or `# v7.0` as the version comment fails; only `vN.N.N` passes (`check_action_pins.py:10`). That is deliberate and tested. It does not check `services:` or `container:` images. The workflow pins them by digest by hand, and both digests I checked match Docker Hub (see below), but a future unpinned image would not be caught.

### L4. Extra things in CI and the runbook beyond the brief
- A `workflows` job (actionlint plus pin check). Useful. Not in the brief, but the brief's "pin check" job lives here.
- The script tests, a tools-lockfile hash install, SHA-256 verification of the gitleaks and actionlint downloads. All fine.
- No `push` trigger and no merge queue trigger. Fine for a pull-request-only flow; if branch protection later uses a merge queue it needs `merge_group`.

## What I ran, and what happened

1. **Install and check.** `make install`: 661 npm packages added, only `EBADENGINE` warnings (two locked packages want node >=22.18, local is 22.14.0; CI uses 22.24.0). `make check`: exit 0. Python: 68 files formatted, ruff "All checks passed", mypy "no issues found in 12 source files", import-linter passes, pytest **5 passed**. JS: prettier clean, eslint clean, types ok for web, field, contracts, rules, vitest **4 files, 4 tests passed**.
2. **New targets.**
   - `make audit`: stable-version check passes, `pip-audit` on `requirements/dev.txt` finds nothing, `npm audit` fails on minimatch (H1). Exit 2 from make.
   - `make secrets`: installs a SHA-256-verified gitleaks 8.30.1 into `.make/bin`, scans commits (4 scanned) and a snapshot of tracked and unignored files. Passes on the clean tree, 3 seconds.
   - `make workflows`: pin check ("every action in 1 file(s) is pinned") and actionlint 1.7.12. Exit 0, so the YAML parses and actionlint finds no syntax errors.
   - Cold tools install, reproduced in a fresh venv: `pip install --only-binary :all: --require-hashes -r .github/requirements/tools.txt` succeeds on Python 3.10; `pip-audit` and `import packaging, yaml` work.
3. **Proofs.**
   - Secret scan: planted `scratch_planted_secret.txt` (a fake AWS key id and secret) → `make secrets` exit 2, "leaks found: 2" (`aws-access-token`, `generic-api-key`). Removed → exit 0. Also planted a Postgres URL with a password on a non-local host → exit 2, rule `connection-string-password`. Removed → exit 0.
   - Pin check: planted `.github/workflows/zz-scratch.yml` with `uses: actions/checkout@v4` → script and `make workflows` exit non-zero: `zz-scratch.yml:7: actions/checkout@v4 is not pinned to a full commit SHA`. Removed → exit 0.
   - Stable check: changed `prettier` to `4.0.0-beta.1` in the root `package.json` → "not an exact stable version", exit 1. `^3.10.3` also fails (exact versions required). Changed `pytest==9.2.0` to `9.2.0rc1` in `requirements/dev.txt` → "pytest resolves to pre-release 9.2.0rc1", exit 1. A requirement missing from its lockfile → exit 1. Every planted change was reverted from backups taken first. Final `git status` empty.
4. **Script tests.** 31 passed. Not in `make check` (M1).
5. **`ci.yml` step by step.**
   - Triggers, `permissions: {}` at top with `contents: read` per job, no secrets, no `pull_request_target`: correct.
   - Action SHAs match the tags `v7.0.1`, `v7.1.0`, `v7.2.0` on GitHub (`git ls-remote`). The inputs used (`persist-credentials`, `python-version`, `node-version`, `package-manager-cache`) exist in those action versions (read from their `action.yml`).
   - Node 22.24.0 is in the `actions/node-versions` manifest. Python 3.10.22 exists for linux x64 ubuntu-24.04 in `actions/python-versions`. 22.24.0 satisfies the lockfile's `>=22.18` engines.
   - The service image digests match the registry: `postgres:19.0-alpine` sha256:6b82e2d3… and `redis:8.12.2-alpine` sha256:7c001f90….
   - `check`: `make install`, `make up`, `make check`, script tests are all valid. `make up` runs `apps/api` + `infra/check_services.py`, which works without `.env` when the env vars are set (tested with unreachable ports).
   - `build-web`: `make install-js` then `npm run build --workspace @easylocker/web`. I ran the same build locally: Next.js 16.5.3 compiled, 3 static pages, 80 seconds, no network needed.
   - `secrets`: `fetch-depth: 0` so history is available; `make secrets` needs `curl`, `tar`, `sha256sum`, all on ubuntu-24.04.
   - `audit`: sets up Python and Node. It needs no `npm ci` because `npm audit` reads the lockfile. It will fail on first run (H1).
   - `workflows`: fine.
   - Nothing else I could find that fails on the first run apart from `audit`.
6. **Brief coverage.** Install: yes. `make check`: yes. Web build: yes (`build-web`). Secret scan: yes. Python audit and Node audit: yes (`audit`, Node red until H1 is fixed). Pin check: yes (`workflows`). Stable-version check: yes (inside `make audit`). Pull requests into `develop`, `release` and `main` only: yes. Missing: nothing. Extra: see L4.
7. **`docs/runbooks/repo.md`.** Every command I tried works: `make secrets`, `make audit`, `make workflows`, `npm run build --workspace @easylocker/web`, `.make/dist/venv/bin/pre-commit` (present, config valid), the `pip-compile` command (reproduces the committed `tools.txt`), the `pip-audit` command (runs, reports the 12 `filelock` advisories as the runbook says), and the `git ls-remote` command (returned the right SHA for `v7.0.1`). I did not run `pre-commit install`, and the GitHub settings steps cannot be checked from here. One correction: the "Branch protection" list asks for the `audit` check to be required, and that check is red until H1 is fixed.

## What I could not check

- Any behaviour on a real GitHub runner (first run, service container networking, action inputs at run time, `package-manager-cache` behaviour, permissions).
- That Expo, Metro or `expo-fingerprint` run correctly with `minimatch` 11.0.22.
- `pre-commit install` and the hooks end to end (they modify the shared `.git` and rewrite files).
- The branch-protection and Actions settings in the runbook (GitHub settings).
- Whether Postgres 19 service containers accept the `+psycopg` URL: nothing in the repo connects to the database yet, and I never connected to ports 5432 to 5434.
- gitleaks on a secret that is already in git history (I could not commit); only the working-tree scan was proven to fail.
- Any use of the downloaded gitleaks/actionlint from a cold cache: both were already present in `.make/bin`, so I did not re-run the download and checksum path.
