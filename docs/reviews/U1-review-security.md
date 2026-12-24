# U1 security review (CI and supply chain)

Reviewed: commit `d1db1ba` on `feat/p04-ci` against `docs/implementation-plan` (13 files). Reviewer changed no code and made no commits. Scratch experiments were done in the session scratchpad only, with the unit's own `gitleaks` 8.30.1 binary and scripts, on invented fake secrets.

## Verdict: merge after fixes

The core is sound. Every `uses:` is pinned to a real commit, both service images are pinned to real digests, both downloaded tools are checked against the upstream checksums, and there is no `pull_request_target` and no secret use. The workflow never puts a `${{ }}` expression into a `run:` script. I found no way to exploit the workflow from a fork pull request.

The weak spots are in the secret scanner. One allowlist hole lets a database password through, history scanning misses merge-only changes, and the default gitleaks path exclusions are not documented. Two checks stop short of what the brief promised: the pin check ignores `container:` and `services:` images, and the stable-version check skips `peerDependencies` and `overrides`. All of these are small fixes.

## What I verified (so you can rely on it)

| Check | Result |
|---|---|
| `actions/checkout` `3d3c42e5…` is `v7.0.1` | Matches. `git ls-remote` on the public repo shows `refs/tags/v7.0.1` at that SHA. |
| `actions/setup-python` `6d4fd22b…` is `v7.1.0` | Matches. |
| `actions/setup-node` `8fccf151…` is `v7.2.0` | Matches. |
| `postgres:19.0-alpine@sha256:6b82e2d3…` | Digest equals what Docker Hub serves for that tag today (anonymous registry read). |
| `redis:8.12.2-alpine@sha256:7c001f90…` | Same, matches. |
| gitleaks 8.30.1 and actionlint 1.7.12 SHA-256 in `install-tool.sh` | Both equal the values in the upstream release checksum files. |
| Node `22.24.0` | Exists in the nodejs.org release index. |

Only public repository names, image names and release URLs were requested. Nothing about this project was sent. This proves the SHA belongs to the tagged release today. It does not prove the upstream tag was never moved, and it does not review the action source code.

Other things that are correct:
- `permissions: {}` at the top, then `contents: read` per job. No job needs more.
- Trigger is `pull_request` only. `persist-credentials: false` is on every checkout. `fetch-depth: 0` is used only in the secrets job. Caches are off (`package-manager-cache: false`, no `cache:` on setup-python), so there is no cache-poisoning path from a fork.
- The only `${{ }}` uses are `github.event.pull_request.number` (an integer, used in the concurrency group) and `env.*` values the file itself defines, and only in `with:`. Nothing comes from a title, branch name or body.
- npm: `npm ci`, `.npmrc` has `ignore-scripts=true`, `registry=https://registry.npmjs.org/`, and every `resolved` URL in `package-lock.json` (728) is on that host. The only non-registry entries are the four workspace links. Python: `pip install --require-hashes`; the tools lockfile also uses `--only-binary :all:`. There is no `--index-url` or `--extra-index-url` anywhere. The workspace scope `@easylocker/*` is enforced to be `file:` by the stable-version check, so a scope squatted on npmjs cannot replace them.
- Pre-commit: every hook is `repo: local`, so there is no remote `rev:` to pin. The gitleaks hook goes through the same checksum-verified installer. No `curl | sh` anywhere in the unit.
- The pin-check does catch what I threw at it: `@v4`, `@main`, `docker://alpine:3`, an uppercase SHA, a missing or malformed version comment, a flow-style `{ uses: ... }`, an anchored value, a quoted value, a reusable workflow on `@main`, and an unpinned action inside a composite `.github/actions/*/action.yml`.

## High

None.

## Medium

### M1. The connection-string allowlist can be used to hide a remote password
`.gitleaks.toml:7-11` (rule `connection-string-password`).
The local-host allowlist uses `regexTarget = "match"` and the pattern `@(?:localhost|127\.0\.0\.1|\[::1\])(?::\d+)?(?:/|$)` is searched anywhere inside the matched text, not at the host position. **Reproduced.** In a scratch directory:
- `postgres://app:<pw>@db.prod.example.net:5432/app` is reported.
- `postgres://app:<pw>@db.prod.example.net/app?alt=@localhost/` is **not** reported.
- `postgres://app:<pw>@localhost:5432/app` is not reported, as intended.

A person (or a pasted URL) that happens to contain `@localhost/` later in the string silently disables the rule. Real-world cause is accidental more than malicious (a query-string, a comment, a proxy URL), but the whole purpose of the rule is to catch remote passwords.
Fix: anchor the allowlist to the host that follows the credentials, for example `regexTarget = "match"` with `^[^@]*:[^@/]*@(?:localhost|127\.0\.0\.1|\[::1\])(?::\d+)?(?:/|$)` (the first `@` after the scheme), or drop `?` and `@` from the part of the match after the host. Add the bypass string as a test fixture so it stays caught.

### M2. History scan does not see changes that exist only in a merge commit
`.github/scripts/scan-secrets.sh:12` (`--log-opts=HEAD`).
`git log -p` shows no diff for merge commits by default. **Reproduced.** I built a repo where a secret was added only while resolving a merge, then removed in the next commit: the script reported "no leaks" for history and for the working tree, so the secret sits in history unseen. With `--log-opts="-m HEAD"` the same repo reports it. The squash/rebase flow described in the runbook makes this rare, but merge commits from `develop` into feature branches are normal, and the unit's own claim is "scans the branch history".
Fix: `--log-opts="-m HEAD"`. Expect each merge to be scanned against each parent; findings that already exist in a parent are reported once per parent but share a fingerprint.

### M3. Pin check ignores `container:` and `services:` images
`.github/scripts/check_action_pins.py:23-32` (only keys named `uses` are inspected).
**Reproduced.** A workflow with `container: node:latest` and `services: s: image: redis:latest` passes the check. Today the two service images in `ci.yml` are pinned by hand (verified above), and the runbook says to edit them by hand, so the policy depends on every future editor remembering. The brief asked for a job that fails when anything is unpinned; images are the other half of the pull-in surface. A `docker://` step is covered, a `container:` is not.
Fix: also walk `jobs.*.container` (string or mapping with `image`), `jobs.*.services.*.image`, and fail unless the value matches `@sha256:<64 hex>`. Add tests alongside the existing ones.

### M4. Python 3.10 is end of life
`ci.yml:15` (`PYTHON_VERSION: "3.10"`), `docs/runbooks/repo.md:75`.
Python 3.10 reached end of life in October 2026; this review is dated December 2026. CI runs the project's tests, and builds the tools venv, on an interpreter that no longer gets security fixes. The unit's own hand-over already notes one consequence: `filelock 4.1.0` in the tools lockfile has advisories whose fixes need Python 3.11, and the tools lockfile is therefore left out of `make audit`. So a vulnerable build tool is accepted and its audit is switched off. This is a project-wide decision (the app also targets 3.10), so I rate it Medium rather than High, but it should be a decision, not a drift.
Fix: move the project and CI to Python 3.12 or later and regenerate both lockfiles, or record the 3.10 decision with an owner and a date. Meanwhile add the tools lockfile to the audit with an explicit, dated ignore for that one advisory instead of excluding the whole file.

## Low

### L1. gitleaks default path exclusions hide secrets in several file names (undocumented)
`.gitleaks.toml:4-5` (`useDefault = true`) and runbook line 98 ("never a whole directory").
**Reproduced.** With this config, a fake AWS key pair placed in each of these was **not** reported: `node_modules/x/a.js`, `package-lock.json`, `yarn.lock`, `gitleaks.toml`, `sub/.gitleaks.toml`, `a.svg`. It was reported in `vendor/a.txt`, `a.md` and `.env.example`. The exclusions come from gitleaks' built-in allowlist, not from this repository, so the unit did not "add" them, but the runbook's "no whole directory" claim reads as if nothing is excluded. Worst realistic case: an authenticated registry URL or token in a `resolved` field of `package-lock.json`, or a secret pasted into an SVG or into a file called `gitleaks.toml` in any folder.
Fix: write the list in the runbook; add a small repo-local check that greps `package-lock.json` `resolved` values for anything other than `https://registry.npmjs.org/`; or override with a custom `[allowlist]` and `useDefault` only for rules.

### L2. The configuration, scripts and Makefile that judge a pull request come from the pull request
`ci.yml`, `Makefile:64-81`, `.gitleaks.toml`, `.gitleaksignore`, `scan-secrets.sh`.
A change can weaken the scan and the check that would catch it in the same pull request. This is true of any `pull_request` workflow, and the runbook (line 48) already says to read these paths and to add CODEOWNERS later. I list it so it is not forgotten: until CODEOWNERS exists, every pull request touching those paths needs a deliberate read. Optional hardening: make the `secrets` job run the scan with the config from the base branch (`git show origin/${{ github.base_ref }}:.gitleaks.toml`, passing the base ref through `env`, not into the script text).

### L3. No scheduled run, and no `push` run after merge
`ci.yml:3-5`.
Audit and secret results are only produced when someone opens a pull request. A new advisory for a pinned dependency stays invisible until the next change. Also a pull request that targets a feature branch gets no CI.
Fix: add `schedule:` (weekly) and `workflow_dispatch:` for the `audit` and `secrets` jobs, with the same `contents: read`.

### L4. The stable-version check skips some manifest sections and directories
`.github/scripts/check_stable_versions.py:18,35-38,64-66`.
**Reproduced** with a scratch tree: `peerDependencies` (`"p": "next"`) and `overrides` (`"o": "1.0.0-beta.1"`) are not checked; a `package.json` inside a directory named `dist` is not checked; transitive pre-releases in the lockfile are out of scope (the brief says direct, so fine). The hand-over's proposed fix adds an `overrides` entry, which would be a direct pin that is never checked. The other ranges (`^`, `npm:` aliases, `github:`, `latest`, `*`) are correctly rejected. Python is read only from `requirements/*.in` and the tools `*.in`; the `pyproject.toml` files currently declare no dependencies, so nothing is missed today.
Fix: include `peerDependencies` and `overrides` (walk nested objects), and take the manifest list from the root `workspaces` globs instead of a name-based skip list.

### L5. The pin check does not read local action definitions outside `.github/actions`
`check_action_pins.py:13-20`.
`uses: ./some/other/dir` is accepted by `problem()` and `definition_files()` only reads `.github/actions/**/action.*` and a root `action.*`. A composite action kept elsewhere is never inspected.
Fix: resolve each `./path` reference and scan its `action.yml`/`action.yaml`, or require local actions to live under `.github/actions`.

### L6. A pinned SHA is trusted to match its comment, and cannot be proved to be on the tagged release
`check_action_pins.py:10`.
The comment is only checked for shape (`# v1.2.3`). A pin to a commit from a fork of the action's repository (an "impostor commit"), with a lying comment, passes. Today's pins are correct (verified above). The runbook's update recipe (`git ls-remote`) is fine.
Fix: optional. A manual `make verify-pins` that runs `git ls-remote` for each pin and compares to its comment, run by the maintainer when updating. There is no automatic pin update either (no Dependabot or Renovate configuration), so pins will age without anyone being told: consider Dependabot for `github-actions` and `npm`/`pip` with a cooldown.

### L7. `install-tool.sh` hardening
`.github/scripts/install-tool.sh:30-31`.
- `--proto '=https'` is set but redirects are not limited; add `--proto-redir '=https'`.
- The skip-if-present test (`[[ ! -x "$target" ]]`) trusts a binary already in `.make/bin` without re-checking its hash. In CI this is a fresh checkout so it is fine; on a developer machine a replaced binary would be run again by the pre-commit hook. Re-hash the cached binary, or store the archive hash next to it.
- Linux x86_64 only, stated clearly. Fine.

### L8. Service containers
`ci.yml:23-45`.
`POSTGRES_HOST_AUTH_METHOD: trust` and an unauthenticated Redis are acceptable because both are bound to `127.0.0.1` on a throwaway runner. Keep the `127.0.0.1:` prefix. If a later change drops it, the port is exposed on the runner's network. Noted so nobody copies this block elsewhere.

### L9. Same `check` job runs fork code with the runner's tools, as intended
Not a defect. With no secrets and a read-only token, a fork can only burn runner minutes. The runbook's setting "require approval for all external contributors" is the right backstop and should stay.

## Runbook (`docs/runbooks/repo.md`): missing or wrong

Branch protection (lines 30-48):
- Correct and good: block deletes and force pushes, empty bypass list, required checks, up-to-date branches, read-only workflow token, approval for external contributors, SHA-pinning setting, push protection.
- Missing: when selecting required status checks, pin each one to the GitHub Actions app as its source, otherwise another app can post a status with the same name.
- Missing: in Settings, Actions, General, state that "Send write tokens to workflows from fork pull requests" and "Send secrets and variables to workflows from fork pull requests" stay off.
- Missing: dismiss-stale-approvals and "require approval of the most recent reviewable push" once there are two maintainers. With approvals at 0 for a single maintainer, the status checks are the only gate, so M1-M3 matter more.
- Missing: tag protection (or a tag ruleset) for release tags, and restricting who may push to `release` and `main`.
- Missing: a pointer to environments with required reviewers for deployment secrets once any exist, and to OIDC instead of stored cloud keys.
- Line 43 wording: GitHub's option is "Allow `<org>`, and select non-enterprise, actions" with "Allow actions created by GitHub"; fine, but note that it must be combined with the SHA requirement as written.

Secret rotation (lines 85-98):
- Correct: treat as compromised once pushed, rotation not history rewrite, the Kenya 72-hour notification window, never paste the secret.
- Step 1: "issue the replacement first and revoke as soon as it is live" is risky advice for a confirmed leak. Say: do this only when revoking would cause an outage, and cap the overlap (for example one hour). Otherwise revoke at once.
- Missing: if the leaked value is a signing or encryption key (JWT secret, locker-code or custody key, HMAC key for devices), rotating the credential is not enough: say what happens to tokens and records already issued and to data encrypted with it. This platform has several such keys.
- Missing: check forks, clones, CI logs and build artifacts, and ask GitHub to purge cached views if the repository was ever public.
- Missing: the notification duty to affected data subjects in addition to the Commissioner, and that a processor must tell the controller promptly.
- Step 5 is accurate. Note `.gitleaksignore` is itself a file a pull request can edit (see L2).

## Not checked

- I did not run any workflow on GitHub (none has ever run). I did not run `actionlint` or `make workflows`/`make audit` end to end; I exercised the scripts and gitleaks directly.
- I did not review the source of `actions/checkout`, `setup-python` or `setup-node`, or the contents of the two container images. I verified tag-to-SHA and tag-to-digest only, as of today.
- I did not check the 568-line `tools.txt` package by package. I confirmed it has `--hash` pins on every entry (469 hash lines), no index options, and is installed with `--require-hashes --only-binary :all:`. I did not run `pip-audit` on it.
- I did not run `npm audit`; the hand-over already says it is red because of `minimatch` 10.2.6 and proposes an override.
- I did not test GitHub settings, rulesets, or the behaviour of required checks. I did not test pre-commit end to end.
- gitleaks behaviour is from version 8.30.1 only. The default exclusion list may change in other versions.
- Not security, but seen in the hand-over: the `check` job does not install the PostgreSQL 19 server binaries that unit rule 4's tests use; that will fail in CI.
