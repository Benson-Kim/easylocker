# Work units

Each unit is one session's job. A unit owns the paths it lists and touches nothing else. The integrator merges.

Rules for every unit:

1. Read `CLAUDE.md`, then the documents the unit names. Follow the owner's global rules: load `engineering-standards` before designing; `clean-architecture` for new modules; the secure-coding skills for the area touched.
2. Work only inside the unit's paths. If another path must change, stop and report it instead.
3. Latest stable dependencies only, pinned, added through the lockfiles. No Docker on this machine.
4. Tests that need Postgres start a private throwaway cluster from `/usr/lib/postgresql/19/bin` on a unix socket in a temporary directory. Never connect to the system clusters on ports 5432, 5433 or 5434.
5. Security testing only against localhost or that throwaway cluster.
6. No comments unless needed; no plan ids in code.
7. Commit to the unit's branch with plain messages and no AI attribution trailer. Never push.
8. Finish with the Close-out block from `CLAUDE.md`, plus: what was not done, what was not verified, and every decision made that the brief did not dictate.

Review of a finished unit: independent reviewers read the diff against the brief and the domain documents, run `make check`, and report findings with file and line, ranked by severity. Reviewers change nothing.
