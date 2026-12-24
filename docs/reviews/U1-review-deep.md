# U1 deep review: CI and supply chain

Reviewed: commit `d1db1ba` on `feat/p04-ci` against `docs/implementation-plan`, on 2026-12-24. Every experiment ran in a throwaway clone. "Reproduced" means I ran it there. The workflows have never run on GitHub, and I did not run them there either.

I read `U1-review-security.md` after finishing my own bypass tests. Where we overlap, the results agree.

## Verdict: merge after fixes

The structure is good: one small workflow, thin jobs that call `make`, least privilege, real pins, checksummed tools, and tests for the guards. Three things must be settled first:

1. The `audit` job is red today, and **the fix proposed in the unit's hand-over breaks Expo's fingerprint tool**. It turns the audit green by dropping a needed module from the lockfile. A working recipe is in section 5.
2. Once U2 merges, the `check` job will be red: 121 tests need PostgreSQL 19 programs that the runner does not have. The change is in section 4.
3. The runbook's update commands do not update anything, and the audit exception it describes cannot be made for Node.

## 1. Requirements

| Requirement | Source | Status | Evidence |
|---|---|---|---|
| Pull requests into `develop`, `release`, `main` | both | Met | `ci.yml:3-5` |
| `make install`, `make check` | both | Met | `ci.yml:61-63`; both pass in a fresh clone |
| Build the web app | brief | Met | `ci.yml:66-82`; build passes locally |
| Build **each** app | P04 | Partly | The field app is never bundled. `expo export --platform android` works locally (about 2 minutes) |
| gitleaks | both | Met, with gaps | `ci.yml:84-94`; gaps in M5 |
| Audit Python and Node | both | Partly | Runs and is strict, but is red now. The tools lockfile is left out (`repo.md:75`) |
| Fail on unpinned actions | both | Met for `uses:` | Images and some local actions escape (M6) |
| Actions pinned to a SHA with a version comment | both | Met | All three SHAs match their upstream tags |
| Least-privilege permissions per job | both | Met | `permissions: {}`, then `contents: read` per job |
| No secrets for forks, no `pull_request_target` | both | Met | None used |
| Postgres 19 and Redis as service containers | brief | Met | `ci.yml:23-45`; digests match Docker Hub. No test uses them yet |
| pre-commit with gitleaks, ruff, prettier | both | Met | `.pre-commit-config.yaml`. I did not run the hooks |
| Runbook: protection, branch flow, leaked secret | both | Met | `docs/runbooks/repo.md`; update steps are wrong (M2) |
| Pre-release check on direct dependencies | brief | Met for the common cases | Gaps in M8 |
| Planted secret fails, clean tree passes | both | Met locally | Reproduced: clean 0, untracked file 1, secret removed later but still in history 1 |
| Planted `@v4` fails | brief | Met | Reproduced |
| Workflows parse | brief | Met | `make workflows` runs actionlint and passes |
| Says plainly that nothing ran on GitHub | brief | Met | Hand-over note 6. The runbook does not say it |

## 2. Attempts to defeat each guard

All reproduced.

**Action pins** (`check_action_pins.py`)

| Attempt | Result |
|---|---|
| Reusable workflow on `@main`; `docker://` tag; `@v4` quoted, in a flow map, on the next line, through an anchor, or with an escaped key; uppercase SHA | Caught |
| Unpinned step in a composite action under `.github/actions` | Caught (the unit's own test) |
| `uses: >-` folded over lines; two YAML documents in one file | Fails, but as a Python traceback |
| Composite action outside `.github/actions`, for example `./tools/setup` | **Gets through** |
| Docker action with `image: docker://alpine:latest` | **Gets through** |
| `container:` or `services:` image by tag | **Gets through** |
| 40-hex name that is not the tagged commit, with a false `# v7.0.1` | **Gets through**; cannot be detected offline |
| `run: npx x@latest` or `curl … \| bash` | **Gets through**; outside the brief |

**Stable versions** (`check_stable_versions.py`)

| Attempt | Result |
|---|---|
| Node ranges, `rc`, `beta`, `next`, git, URL, `npm:` alias, `workspace:` | Caught |
| Python pre-release lock; `name @ git+…`; bare `git+…` | Caught (the last as a traceback) |
| Python extras left in the lockfile | Caught as "missing"; fails closed |
| Node `peerDependencies`, `overrides`, or a package under a folder named `dist` | **Gets through** |
| `@easylocker/x` as `file:` pointing to a tarball outside the repository | **Gets through** |
| `--pre`, `--extra-index-url`, `-e git+…` lines in a `.in` file | **Gets through**: every line starting with `-` is skipped (line 26) |
| `-r ../other.in`; a requirements file elsewhere; `pyproject.toml` | **Gets through** |
| Same package locked twice with markers, pre-release first | **Gets through**: the last entry wins |
| `foo>=999` while the lock says `1.0.0` | **Gets through**: lock and `.in` are not compared |
| `expo` `59.0.7`, published only under the `next` tag | **Gets through**: the number looks stable (read from the code and the registry) |
| Transitive pre-release | Out of scope by the brief. One exists: `gensync 1.0.0-beta.2` |

**Secret scan**

| Attempt | Result |
|---|---|
| Token in source, `.env`, JSON, notebook, minified JS, `docs/`, `vendor/` | Caught |
| A line ending in the comment `gitleaks:allow` | **Gets through** |
| `package-lock.json`, `yarn.lock`, `pnpm-lock.yaml`, `go.sum`, `gradle.lockfile`, any `.gitleaks.toml`, `node_modules/`, `.svg`, `.png`, `.pdf` | **Gets through**: gitleaks' built-in exclusions |
| Inside `.zip` or `.tgz` | **Gets through** |
| Remote database URL that contains `@localhost/` later on | **Gets through** |
| `mongodb://` or `https://` URL with a password; a database password containing `/` | **Gets through** |
| Short, word-like password in an env file | **Gets through**; no scanner catches these reliably |
| Added in a merge commit and removed later | **Gets through** the history scan |
| In a commit message | **Gets through** |

**Audits.** Any severity fails both audits, and dev dependencies count. That is a sound strict default. There is no way to record an exception and nothing expires (M1).

## 3. Will the first run on GitHub pass?

**No. `audit` will fail; I expect the other four to pass.** After U2 merges, `check` fails too.

| Job | Expected | Notes |
|---|---|---|
| `check` | Pass now | Python 3.10 is no longer preinstalled on `ubuntu-24.04`, but 3.10.22 is published for it and `setup-python` downloads it. Node 22.24.0 exists. The runner code accepts the `127.0.0.1:5432:5432` port form. Expect about 5 minutes of the 25 |
| `check`, after U2 | **Fail** | Merged tree: 459 tests pass here; with the PostgreSQL 19 programs hidden, 338 pass and **121 error** at `initdb`. The runner has PostgreSQL 16 only |
| `build-web` | Pass | Built locally |
| `secrets` | Pass | About 35 seconds locally |
| `audit` | **Fail** | `npm audit`: 3 moderate, exit 1. `pip-audit` on the app lockfile is clean |
| `workflows` | Pass | The runner has shellcheck and this machine does not, so actionlint can report more in CI than locally |

`make check` behaves the same in both places apart from Node: 22.14.0 here against 22.24.0 in CI, and two locked packages want at least 22.18. There is no caching, which costs a minute or two per job and avoids cache poisoning; keep it that way.

## Findings

### High

**H1. The audit is red, and the handed-over fix removes a needed module.** Reproduced. `Makefile:72`; hand-over note 1.
Following the note (override, delete `node_modules/minimatch` from the lockfile, reinstall) gives "0 vulnerabilities" because `@expo/fingerprint` then has **no** `minimatch`. After `npm ci`, creating a fingerprint fails with `Cannot find module 'minimatch'`. Nothing in CI would notice: `npm ls` exits 0, and `expo export` still succeeds.
Fix: section 5.

**H2. `check` turns red when U2 merges.** Reproduced by hiding the PostgreSQL 19 programs. `ci.yml:18-64`.
Fix: section 4, in the same merge as U2.

### Medium

**M1. There is no workable audit exception.** `repo.md:81-83`, `Makefile:71-72`.
The runbook allows "an exception for that one advisory". `npm audit` has no such option, so the only quick ways out are the ones the runbook forbids. `pip-audit` has `--ignore-vuln`, but without an expiry. The decision is kept only in a pull request.
Fix: add `.github/audit-exceptions.json` with `id`, `package`, `reason`, `owner` and `expires`. Add a small script that reads `npm audit --json`, collects the advisory URLs in `via`, and fails on any advisory not listed, any expired entry, and any entry that no longer matches. Generate the `--ignore-vuln` options from the same file. Test it with an injected date.

**M2. The runbook's update commands keep the old version.** Reproduced: a lock on `packaging==24.0` stayed there after the runbook command and moved only with `--upgrade-package`. `repo.md:69-73`, `repo.md:83`, `Makefile:30`.
`tools.in` lists names only, so editing it cannot change a version. "Rebuild the lockfile" after an advisory has the same problem.
Fix: document `--upgrade-package <name>`, and let `make lock` accept it, for example `make lock UPGRADE=<name>`. Add the npm steps, including section 5 for transitive packages.

**M3. Python 3.10 is past end of life.** `ci.yml:15`.
Support ended in October 2026. It is also why `filelock 4.1.0` stays vulnerable (44 advisories listed) and why the tools lockfile is not audited.
Fix: owner decision. I recommend moving the whole project to 3.13 or 3.14 in its own change, then adding the tools lockfile to `make audit`. Changing `ci.yml` alone would not match development machines.

**M4. `make install` runs an unpinned build tool.** Reproduced: pip built with `setuptools` in a temporary build environment. `Makefile:24`, with `setuptools>=68` in each `pyproject.toml`.
Each install fetches the newest `setuptools` without a hash and runs it. This predates U1, but it is the one gap in "everything is pinned". `setuptools==84.2.1` is already hashed in `dev.txt`.
Fix: add `--no-build-isolation` to line 24. I tested this on one package.

**M5. Secret scan holes that are cheap to close.** Reproduced. `scan-secrets.sh:20-22`, `.gitleaks.toml:17`.
Fixes, all tested:
- Pass `--ignore-gitleaks-allow` to both scans.
- Use `--log-opts="-m HEAD"` so merge commits are read.
- Start the local-host pattern with `^[^@]*`, giving `^[^@]*@(?:localhost|…)`.

Also list gitleaks' built-in exclusions in the runbook.

**M6. The pin check misses images and some local actions.** Reproduced. `check_action_pins.py:13-32`.
Fix: require a digest on `container`, `services.*.image` and `runs.image`, and follow every `./` reference to its action file. Add each case to the tests. The GitHub setting in `repo.md:44` is a useful second layer for actions, not images.

**M7. Nothing runs without a pull request.** `ci.yml:3-5`.
A new advisory against deployed code stays unseen until someone opens one.
Fix: a weekly `schedule` plus `workflow_dispatch` for `audit` and `secrets`. The concurrency group must then fall back to `github.ref`, since there is no pull request number.

**M8. The stable-version check has gaps the next change will use.** Reproduced, except the `next` tag case. `check_stable_versions.py:16-27`.
Fix: read `overrides` (nested) and `peerDependencies`; reject any `.in` line starting with `-` other than `-r` to a file in the same folder; check that the locked version satisfies the requirement. The `next` tag case needs a registry lookup, so make it a line in the runbook.

### Low

- **L1. The field app is not built in CI.** Add an `expo export` job, or record that it waits for the field work.
- **L2. No single command runs what CI runs.** `check` also runs `.github/scripts/tests` (`ci.yml:64`), which `make check` and the runbook table leave out. Add a `make ci` target covering `check`, script tests, web build, `secrets`, `audit` and `workflows`, and have the jobs call the same targets.
- **L3. Values that will drift.** The Python version is in `ci.yml`, `ruff.toml`, `mypy.ini` and each `pyproject.toml`; the Node version is in `ci.yml` and `engines`; image tags are in `ci.yml` and `infra/docker-compose.yml`. Add `.nvmrc` and `.python-version`, use `node-version-file` and `python-version-file`, and raise `engines.node` to `>=22.18`.
- **L4. Two guards crash instead of explaining.** Folded `uses` (`IndexError`, line 51) and a bare `git+` requirement. They fail safely; print the file and line.
- **L5. `apps/web/tsconfig.tsbuildinfo` is tracked** and `make check` rewrites it, so the tree is dirty after every run. It predates U1. Untrack and ignore it.
- **L6. Pins can disagree with their comments.** Add a `make verify-pins` that compares each SHA with `git ls-remote`, for use when updating.

## 4. PostgreSQL 19 tests in CI

**Recommendation: install `postgresql-19` on the runner and use the same private-cluster fixture as development machines.**

| | Private cluster on the runner | Service container through `DATABASE_URL` |
|---|---|---|
| Same path locally and in CI | Yes | No, two paths to maintain |
| Change to U2's tests | None | An external-server mode, superuser access, and a version 19 `psql` |
| Isolation | New cluster and random passwords per run | One shared server with `trust` sign-in |
| Cost | An apt install, probably under a minute | Image pull, already in place |
| Pinning | Signed apt repository; minor version floats within 19 | Exact digest |

The floating minor version is the real cost. An exact apt version would break when the repository drops old builds, so print the version instead. This departs from the brief's "Postgres as a service container", so the integrator should agree to it.

**Change in `ci.yml`, job `check`:** delete the `postgres` service, delete `DATABASE_URL` from `env`, keep Redis, and replace the last four steps with:

```yaml
      - name: Install PostgreSQL 19
        run: |
          sudo mkdir -p /etc/postgresql-common
          echo "create_main_cluster = false" | sudo tee /etc/postgresql-common/createcluster.conf
          sudo /usr/share/postgresql-common/pgdg/apt.postgresql.org.sh -y
          sudo apt-get install -y --no-install-recommends postgresql-19
          /usr/lib/postgresql/19/bin/postgres --version
      - run: make install
      - run: make db-start
      - run: make migrate
      - run: make up
      - run: make check
      - run: .venv/bin/pytest .github/scripts/tests
```

`DATABASE_URL` has to go because an environment variable overrides the `.local/db.env` file that `make db-start` writes. I ran `db-start`, `migrate`, the Postgres part of `make up`, and `db-stop` on the merged tree and they work. The apt steps are **not tested**. `postgresql-19` 19.0 is published for Ubuntu 24.04, and the repository script ships with `postgresql-common`, which the runner's PostgreSQL 16 should bring.

**What U2's fixture must support:** what it already does: `POSTGRES_BIN` with the current default, a unix socket in a temporary folder, and no dependence on `DATABASE_URL`. It must keep failing, not skipping, when the programs are missing.

## 5. `minimatch`

**Path confirmed:** `@easylocker/field` → `expo 58.1.5` → `@expo/fingerprint 0.22.0` → `minimatch 10.2.6` (range `^10.2.6`). The advisories are fixed in 11.0.1 (`GHSA-g3hv-75wg-m249`) and 11.0.8 (`GHSA-c859-jr93-m5j4`). There is no fixed 10.x, and the newest `@expo/fingerprint` (0.23.1) still asks for `^10.2.6`, so upgrading Expo does not help.

**Real risk is low.** The patterns come from the project's own files at build time, and the module is not in the Android bundle I exported.

**Use the scoped override, not an exception.** With `minimatch 11.0.22` correctly installed, the Android fingerprint, including ignore and negated patterns, has the same hash as before. The bundle also builds, and the audit reports 0. That version is two days old, but ESLint already brings it into this lockfile. An exception would first need M1 built.

Exact change. In the root `package.json`:

```json
"overrides": {
  "@expo/fingerprint": { "minimatch": "11.0.22" }
}
```

Then rebuild those lockfile entries. All **three** must go; removing only `minimatch`, or `minimatch` and `@expo/fingerprint`, loses packages:

```bash
node -e 'const fs=require("fs"),f="package-lock.json",l=JSON.parse(fs.readFileSync(f));for(const k of ["minimatch","@expo/fingerprint","expo"])delete l.packages["node_modules/"+k];fs.writeFileSync(f,JSON.stringify(l,null,2)+"\n")'
npm install --package-lock-only
npm ci
npm ls minimatch
npm audit
```

`npm ls minimatch` must show 11.0.22 **under** `@expo/fingerprint`. If that branch is missing, the lockfile is broken even though the audit is clean. The only version change should be `minimatch`, which moves to the top level.

Record in the runbook: owner, reason, review date 2027-03-31, and "remove when `@expo/fingerprint` accepts minimatch 11".

## 6. Can the owner run this alone?

- **Update an action:** yes. The `git ls-remote` step is clear and correct.
- **Update gitleaks or actionlint:** yes.
- **Update a Python tool or dependency:** no (M2).
- **Record an audit exception:** no (M1).
- **Run exactly what CI runs:** nearly; five commands and one undocumented one (L2).
- **Duplication:** ruff and prettier share their config files, so they will not drift. The gitleaks options are written separately in `.pre-commit-config.yaml` and `scan-secrets.sh`; apply M5 to both.

## 7. Paths and merge conflicts

- **Owned paths:** respected. `make workflows` is an extra target beyond the two in the brief, and is reasonable. The `docs/PROGRESS.md` line was correctly left to the integrator.
- **`feat/p08-rules` (`44623d0`):** merges cleanly.
- **`feat/p05-p06-kernel` (`ac5f63c`):** one text conflict, the `.PHONY` line in `Makefile`. Keep both lists: `db-start db-stop` and `audit secrets workflows`.
- With that resolved, all three branches together pass format, lint, types, import rules, 459 Python tests, the 31 guard tests and `make check-js`.
- **Suggested order:** U1 with fixes, then U3, then U2 together with the section 4 change.

## Worth keeping

Jobs that only call `make`; the pin check reading YAML nodes instead of text; checksummed tool downloads; the scan covering history and working files; all pre-commit hooks local; an honest hand-over note.

## Not checked

- Any run on GitHub, the apt steps in section 4, or the ruleset screens.
- Node 22.24.0 or Python 3.10.22 themselves; local runs used 22.14.0 and 3.10.12.
- The pre-commit hooks end to end, and the source of the three actions.
- An Expo native build or `expo-updates` with the override; only the fingerprint and the JavaScript bundle.
- U2 after `ac5f63c`; that unit is still in progress.
