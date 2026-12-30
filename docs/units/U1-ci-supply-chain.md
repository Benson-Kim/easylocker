# U1: CI and supply chain (plan P04)

Branch `feat/p04-ci`. Owns: `.github/`, `.pre-commit-config.yaml`, `.gitleaks.toml`, `docs/runbooks/repo.md`, and Makefile targets it adds (`audit`, `secrets`).

Build:
- GitHub Actions for pull requests into `develop`, `release` and `main`: `make install`, `make check`, build the web app, secret scan with gitleaks, dependency audit for Python (pip-audit against `requirements/dev.txt`) and Node (`npm audit`), and a job that fails when any action is not pinned to a full commit SHA.
- Every action pinned to a commit SHA with the version in a trailing comment. Least-privilege `permissions` per job. No secrets available to workflows triggered from forks; no `pull_request_target`.
- CI services (Postgres 19, Redis) as workflow service containers. That is CI only; nothing runs in Docker on the development machine.
- pre-commit with gitleaks, ruff and prettier.
- `docs/runbooks/repo.md`: branch protection the owner will apply, the branch flow, how to rotate a leaked secret.
- A check that fails on pre-release versions among direct dependencies in `requirements/*.in` resolution and `package.json` files.

Consult: `detecting-supply-chain-attacks-in-ci-cd`, `implementing-secrets-scanning-in-ci-cd`, `implementing-secret-scanning-with-gitleaks`, `detecting-dependency-confusion`.

Done when: gitleaks run locally fails on a planted fake secret in a scratch file and passes without it (show both); the unpinned-action check fails on a planted `@v4` and passes when removed; workflows parse (actionlint if available, else a YAML load and schema read-through). State plainly that the workflows have not run on GitHub.
