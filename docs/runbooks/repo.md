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
| `check` | format, lint, types, import rules or a test fails | `make check` |
| `build-web` | the web app does not build | `npm run build --workspace @easylocker/web` |
| `secrets` | gitleaks finds a secret in the branch history or files | `make secrets` |
| `audit` | a dependency has a known vulnerability or is a pre-release | `make audit` |
| `workflows` | an action is not pinned to a commit SHA, or a workflow is invalid | `make workflows` |

The workflow uses no repository secrets, its token can only read contents, and it never uses `pull_request_target`. Keep it that way: a pull request from a fork runs code nobody has reviewed.

`make secrets` and `make workflows` download gitleaks and actionlint into `.make/bin` and verify their SHA-256. The versions and checksums are in `.github/scripts/install-tool.sh`. Linux x86_64 only.

## Branch protection to apply

These are GitHub settings; nothing in the repository applies them. In Settings, Rules, Rulesets, create a branch ruleset for `develop`, `release` and `main`:

1. Restrict deletions and block force pushes.
2. Require a pull request, with one approval, stale approvals dismissed on new commits, and conversations resolved. While there is one maintainer, set approvals to 0: GitHub does not let authors approve their own pull requests.
3. Require the status checks `check`, `build-web`, `secrets`, `audit` and `workflows`, and require branches to be up to date. A check can be selected only after it has run once.
4. Leave the bypass list empty.

In Settings, Actions, General:

1. Set workflow permissions to read-only and do not let Actions create or approve pull requests.
2. Require approval for all external contributors before workflows run.
3. Allow only selected actions: those created by GitHub.
4. Require actions to be pinned to a full-length commit SHA.

In Settings, Advanced Security, turn on secret scanning with push protection where the plan offers it.

A pull request can edit the workflow and the scripts that judge it. Read every change under `.github/`, the `Makefile` and `.gitleaks.toml` with that in mind. Once there is a second maintainer, add a `CODEOWNERS` file for those paths and require code-owner review.

## Pre-commit hooks

After `make install`, once per clone:

```bash
make workflows
```

```bash
.make/dist/venv/bin/pre-commit install
```

The first command also installs the pinned pre-commit. Hooks are shared by every worktree of a clone, so run `make install` in each worktree before committing there. They scan staged changes with gitleaks and format them with ruff and prettier. CI repeats all of it, so skipping a hook does not skip the rule.

## Updating pins

- **Actions:** find the commit of the new release with `git ls-remote https://github.com/<owner>/<repo> 'refs/tags/<version>*'`. If a `^{}` line is shown, use its SHA. Change the SHA and the version comment together.
- **gitleaks and actionlint:** change the version and the SHA-256 in `install-tool.sh`, taking the SHA-256 from the release's checksums file.
- **Service images:** change the tag and digest in `ci.yml`, and the tag in `infra/docker-compose.yml`.
- **CI tools:** edit `.github/requirements/tools.in`, then run:

```bash
.venv/bin/pip-compile -q --generate-hashes --allow-unsafe --strip-extras -o .github/requirements/tools.txt .github/requirements/tools.in
```

The tools lockfile is not part of `make audit`. On Python 3.10 it holds `filelock` 4.1.0, which has published advisories whose fixes need Python 3.11. Audit it by hand with the command below, and add it to `make audit` when the project moves to a newer Python:

```bash
.make/dist/venv/bin/pip-audit --disable-pip --require-hashes -r .github/requirements/tools.txt
```

## When the audit fails

Upgrade to the fixed stable release and rebuild the lockfile. If no fix exists, decide whether the vulnerable code is reachable, and record the decision, its owner and a review date in the pull request before adding an exception for that one advisory. Never lower the threshold for everything.

## A secret has leaked

Treat it as compromised from the moment it was pushed, even to a private repository or a deleted branch. Rotating it is the fix; rewriting history is not.

1. **Revoke** the credential at its provider. If revoking would stop the service, issue the replacement first and revoke as soon as it is live.
2. **Replace** it in the environment that uses it, restart what reads it, and confirm the old value is refused.
3. **Look for use.** Read the provider's access log from the time of the first push until revocation. For a database password, also review connections and roles. If personal data may have been reached, start the data-breach process; in Kenya the Data Protection Act gives a controller 72 hours from becoming aware to notify the Commissioner.
4. **Remove** the value from the code and load it from the environment.
5. **Clear the scan.** Because `make secrets` reads history, it keeps failing. If the commit is only on an unmerged branch, recreate the branch without it. If it is already merged, add the finding's fingerprint to `.gitleaksignore`, only after revocation, and say so in the pull request.
6. **Record** what leaked, when it was revoked, what the logs showed, and what would have stopped it.

Never paste the secret into an issue, a pull request or a chat message.

For a false positive, prefer changing the text. Otherwise add the narrowest possible allowlist entry to `.gitleaks.toml`, never a whole directory.
