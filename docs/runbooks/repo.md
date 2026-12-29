# Repository runbook

## Branch flow

| Branch | Role | Receives |
|---|---|---|
| `feat/pNN-<slug>` | one piece of work | commits |
| `develop` | integration | pull requests from feature branches |
| `release` | release candidate, cut from `develop` | pull requests from `develop`, and fixes |
| `main` | what is deployed | pull requests from `release` |

A fix made on `release` or `main` goes back to `develop` by pull request the same day.

## Checks

Every pull request into `develop`, `release` or `main` runs `.github/workflows/ci.yml`:

| Check | Fails when | Run it locally |
|---|---|---|
| `check` | format, lint, types, import rules or a test fails, including the tests of these guards | `make check` |
| `build-web` | the web app does not build | `make build-web` |
| `secrets` | gitleaks finds a secret in the branch history or files | `make secrets` |
| `audit` | a dependency has an open advisory or is a pre-release, or `package-lock.json` is incomplete | `make audit` |
| `workflows` | an action or image is not pinned, or a workflow is invalid | `make workflows` |

On GitHub `make check` is divided over jobs, and `check` passes only when all of them did:

| Job | Runs |
|---|---|
| `code` | `make check-code check-js contracts-check`, the start of a private database, and `make count-tests` |
| `tests (1)` to `tests (4)` | `make tests PART=1/4` and so on, each with a database of its own |
| `app-and-server` | `make app-and-server`: the field app with its real code, and the pages of a buyer, against this server, which `python -m devdb.stage` starts on a database that disappears |
| `check` | compares the count with what the parts say. A test that no part ran, or that was skipped, fails it |

Whole test files are dealt out by the seconds in `.github/test-times.json`. A file that is not in it counts as an average one, so new tests need nothing. When one part takes much longer than the others, run `make test-times RUN=<run id>` with the id of a green run and commit the file. For a fifth part, add it to `matrix` and `outputs` of `tests` in `ci.yml`.

`make ci` runs all five. `audit` and `secrets` also run every Monday and can be started by hand from the Actions tab. GitHub runs scheduled workflows from the default branch only, and only once the workflow file is there.

As of 2026-12-24 these workflows have never run on GitHub. actionlint accepts them and their commands pass locally, except where this runbook says otherwise. Expect to correct something on the first pull request.

The `code` and `tests` jobs install PostgreSQL 19 on the runner from the PostgreSQL project's signed apt repository, and `code` starts the same private cluster as a development machine (`make db-start`). Exact apt versions disappear from that repository, so the minor version floats within 19 and the jobs print which one they got. The apt steps could not be tested on a development machine; if the first run fails there, start with the `Install PostgreSQL 19` step. For `make up`, Redis runs as a service container pinned by digest. The tests that start and stop a Redis of their own use the `redis-server` of the runner's distribution.

The field app is not built in CI yet. Its build job waits for the field app work; until then only its lint, types and tests are checked.

The workflow uses no repository secrets, its token can only read contents, and it never uses `pull_request_target`. Keep it that way: a pull request from a fork runs code nobody has reviewed.

`make check`, `make secrets` and `make workflows` download gitleaks or actionlint into `.make/bin` the first time and verify the SHA-256 on every run. The versions and checksums are in `.github/scripts/install-tool.sh`. Linux x86_64 only.

## What the guards do not see

gitleaks skips these files through its built-in exclusions, so a secret in one of them is not reported:

- images, fonts, PDFs and other binary documents, including `.svg`
- `package-lock.json`, `yarn.lock`, `pnpm-lock.yaml`, `go.sum` and `gradle.lockfile`
- `node_modules/` and any file named `.gitleaks.toml` or `gitleaks.toml`

`make audit` partly covers `package-lock.json`: every package must come from `registry.npmjs.org` and carry a hash. The scan also misses secrets in commit messages, and short word-like passwords. `gitleaks:allow` comments are ignored on purpose.

The pin check cannot see what a `run:` step downloads. Do not use `npx <package>@latest` or pipe a download into a shell. It also checks only the form of a version comment; `make verify-pins` compares each one with GitHub.

The stable-version check reads version numbers. A release can look stable while its publisher offers it only under a tag such as `next`. Before adding or upgrading an npm package, run `npm view <package> dist-tags` and take the `latest` version. Dependencies belong in `requirements/*.in` or a workspace `package.json`; those are the only files it reads.

## Branch protection to apply

These are GitHub settings; nothing in the repository applies them. In Settings, Rules, Rulesets, create a branch ruleset for `develop`, `release` and `main`:

1. Restrict deletions and block force pushes.
2. Require a pull request, with one approval, stale approvals dismissed on new commits, and conversations resolved. While there is one maintainer, set approvals to 0: GitHub does not let authors approve their own pull requests.
3. Require the status checks `check`, `build-web`, `secrets`, `audit` and `workflows`, each with GitHub Actions as its source so no other app can report them, and require branches to be up to date. A check can be selected only after it has run once.
4. Leave the bypass list empty.
5. Once there is a second maintainer, require approval of the most recent reviewable push, and restrict who can push to `release` and `main`.

Create a tag ruleset for release tags that blocks updating and deleting them.

In Settings, Actions, General:

1. Set workflow permissions to read-only and do not let Actions create or approve pull requests.
2. Require approval for all external contributors before workflows run. Keep "Send write tokens" and "Send secrets and variables" to workflows from fork pull requests off.
3. Allow only selected actions: those created by GitHub.
4. Require actions to be pinned to a full-length commit SHA.

When deployment needs credentials, keep them in a GitHub environment with a required reviewer, and prefer short-lived OIDC tokens over stored cloud keys.

In Settings, Advanced Security, turn on secret scanning with push protection where the plan offers it.

A pull request can edit the workflow and the scripts that judge it. Read every change under `.github/`, the `Makefile` and `.gitleaks.toml` with that in mind. Once there is a second maintainer, add a `CODEOWNERS` file for those paths and require code-owner review.

## Pre-commit hooks

After `make install`, once per clone:

```bash
make tools
```

```bash
.make/dist/venv/bin/pre-commit install
```

The first command also installs the pinned pre-commit. Hooks are shared by every worktree of a clone, so run `make install` in each worktree before committing there. They scan staged changes with gitleaks and format them with ruff and prettier. CI repeats all of it, so skipping a hook does not skip the rule.

## Updating dependencies and pins

A plain `make lock` keeps every version that still satisfies the `.in` files. Name the packages that should move:

```bash
make lock UPGRADE="fastapi starlette"
```

CI tools have their own lockfile:

```bash
make lock-tools UPGRADE=pip-audit
```

For a direct npm package, set the exact version in its `package.json`, then:

```bash
npm install --package-lock-only
```

For a transitive npm package, first see who asks for it with `npm ls <package>`, and upgrade that parent if a newer one accepts the fix. If none does, add a scoped override to the root `package.json`:

```json
"overrides": { "<parent>": { "<package>": "<exact version>" } }
```

npm keeps the old copy while the lockfile still names it. Remove the `node_modules/` entries of the package, its parent and every package above that parent from `package-lock.json`, then run `npm install --package-lock-only`, `npm ci` and `npm ls <package>`. The new version must appear **under the parent**. If the parent's branch is missing, the package was dropped, not upgraded: `npm audit` is then clean and the parent is broken. `make audit` fails on that lockfile.

Other pins:

- **Actions:** find the commit of the new release with `git ls-remote https://github.com/<owner>/<repo> 'refs/tags/<version>*'`. If a `^{}` line is shown, use its SHA. Change the SHA and the version comment together, then run `make verify-pins`.
- **gitleaks and actionlint:** change the version and the SHA-256 in `install-tool.sh`, taking the SHA-256 from the release's checksums file.
- **Redis:** change the tag and digest in `ci.yml`, and the tag in `infra/docker-compose.yml`.
- **PostgreSQL major version:** change the package name and path in `ci.yml`, the default program path used by the database tests, and the tag in `infra/docker-compose.yml`.
- **Python and Node:** change `.python-version` or `.nvmrc`. The Python version is also in `ruff.toml`, `mypy.ini` and each `pyproject.toml`.

The tools lockfile is not part of `make audit`. On Python 3.10 it holds `filelock` 4.1.0, which has published advisories whose fixes need Python 3.11. So known-vulnerable code is present in the tools environment, on development machines and in the `audit` and `workflows` jobs. Python 3.10 itself is past end of life; moving off it is the owner's decision. Until then audit the file by hand, and add it to `make audit` after the move:

```bash
.make/dist/venv/bin/pip-audit --disable-pip --require-hashes -r .github/requirements/tools.txt
```

## When the audit fails

Upgrade to the fixed stable release as described above. If no fix exists, decide whether the vulnerable code is reachable. If the risk is acceptable for now, add an entry to `.github/audit-exceptions.json`:

```json
{
  "id": "GHSA-xxxx-xxxx-xxxx",
  "package": "<package>",
  "reason": "<why this is acceptable for now>",
  "owner": "<who decides again>",
  "expires": "<YYYY-MM-DD>"
}
```

The same file covers npm and Python. Every field is required. The audit fails again the day after `expires`, and also when an entry no longer matches an advisory, so old entries cannot stay behind. Never lower the threshold for everything.

### Overrides in force

| Override | Reason | Owner | Review by | Remove when |
|---|---|---|---|---|
| `minimatch` 11.0.22 under `@expo/fingerprint` | `GHSA-g3hv-75wg-m249` and `GHSA-c859-jr93-m5j4` have no fixed 10.x release, and `@expo/fingerprint` asks for `^10.2.6` | Repository owner | 2027-03-31 | `@expo/fingerprint` accepts minimatch 11 |

After any change to this override or to Expo, `npm ls minimatch` must show 11.0.22 under `@expo/fingerprint`.

## A secret has leaked

Treat it as compromised from the moment it was pushed, even to a private repository or a deleted branch. Rotating it is the fix; rewriting history is not.

1. **Revoke** the credential at its provider at once. Only if that would stop the service, issue the replacement first and keep the overlap under one hour.
2. **Replace** it in the environment that uses it, restart what reads it, and confirm the old value is refused.
3. **Deal with what the key protected.** Replacing a signing or encryption key is not enough. End the sessions and tokens it signed, re-issue locker codes and device credentials derived from it, and re-encrypt data stored under it. Treat records signed with it since the leak as unproven until checked.
4. **Look for use.** Read the provider's access log from the time of the first push until revocation. For a database password, also review connections and roles. If personal data may have been reached, start the data-breach process; in Kenya the Data Protection Act gives a controller 72 hours from becoming aware to notify the Commissioner. Affected people must also be told, and a processor must tell its controller without delay. Confirm the current duties with counsel.
5. **Remove** the value from the code and load it from the environment.
6. **Find the copies.** Check forks, clones, CI logs and build artifacts. If the repository was ever public, ask GitHub Support to purge cached views.
7. **Clear the scan.** Because `make secrets` reads history, it keeps failing. If the commit is only on an unmerged branch, recreate the branch without it. If it is already merged, add the finding's fingerprint to `.gitleaksignore`, only after revocation, and say so in the pull request.
8. **Record** what leaked, when it was revoked, what the logs showed, and what would have stopped it.

Never paste the secret into an issue, a pull request or a chat message.

For a false positive, prefer changing the text. Otherwise add the narrowest possible allowlist entry to `.gitleaks.toml`, never a whole directory.
