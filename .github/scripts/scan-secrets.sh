#!/usr/bin/env bash
set -euo pipefail

usage="usage: scan-secrets.sh <gitleaks binary> [--staged]"
gitleaks="$(realpath "${1:?$usage}")"
mode="${2:-all}"
cd "$(git rev-parse --show-toplevel)"

options=(
  --no-banner
  --redact
  --verbose
  --ignore-gitleaks-allow
  --max-archive-depth 2
  --config "$PWD/.gitleaks.toml"
  --gitleaks-ignore-path "$PWD/.gitleaksignore"
)

case "$mode" in
  --staged) exec "$gitleaks" git "${options[@]}" --pre-commit --staged . ;;
  all) ;;
  *)
    echo "$usage" >&2
    exit 2
    ;;
esac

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
"$gitleaks" git "${options[@]}" --log-opts="-m HEAD" . || status=1
echo "Tracked and unignored files:"
(cd "$snapshot" && "$gitleaks" dir "${options[@]}" .) || status=1
exit "$status"
