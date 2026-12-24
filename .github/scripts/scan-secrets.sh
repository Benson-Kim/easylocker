#!/usr/bin/env bash
set -euo pipefail

gitleaks="$(realpath "${1:?usage: scan-secrets.sh <gitleaks binary>}")"
cd "$(git rev-parse --show-toplevel)"
config="$PWD/.gitleaks.toml"

snapshot="$(mktemp -d)"
trap 'rm -rf "$snapshot"' EXIT

git ls-files --cached --others --exclude-standard -z |
  while IFS= read -r -d '' path; do
    if [[ -f "$path" && ! -L "$path" ]]; then printf '%s\0' "$path"; fi
  done |
  tar --create --null --files-from=- --file=- |
  tar --extract --file=- --directory="$snapshot"

status=0
echo "Commits reachable from HEAD:"
"$gitleaks" git --no-banner --redact --verbose --config "$config" --log-opts=HEAD . || status=1
echo "Tracked and unignored files:"
(cd "$snapshot" && "$gitleaks" dir --no-banner --redact --verbose --config "$config" .) || status=1
exit "$status"
