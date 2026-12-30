#!/usr/bin/env bash
set -euo pipefail

usage="usage: install-tool.sh gitleaks|actionlint <directory>"
tool="${1:?$usage}"
directory="${2:?$usage}"

if [[ "$(uname -s)-$(uname -m)" != "Linux-x86_64" ]]; then
  echo "install-tool.sh supports Linux x86_64 only; put $tool on PATH yourself" >&2
  exit 1
fi

case "$tool" in
  gitleaks)
    version=8.30.1
    archive="gitleaks_${version}_linux_x64.tar.gz"
    url="https://github.com/gitleaks/gitleaks/releases/download/v${version}/${archive}"
    sha256=551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb
    ;;
  actionlint)
    version=1.7.12
    archive="actionlint_${version}_linux_amd64.tar.gz"
    url="https://github.com/rhysd/actionlint/releases/download/v${version}/${archive}"
    sha256=8aca8db96f1b94770f1b0d72b6dddcb1ebb8123cb3712530b08cc387b349a3d8
    ;;
  *)
    echo "$usage" >&2
    exit 2
    ;;
esac

mkdir -p "$directory"
work="$(mktemp -d "$directory/.install.XXXXXX")"
trap 'rm -rf "$work"' EXIT

verified() {
  echo "$sha256  $1" | sha256sum --check --status
}

if ! { [[ -f "$directory/$archive" ]] && verified "$directory/$archive"; }; then
  curl --fail --silent --show-error --location --proto '=https' --proto-redir '=https' \
    --connect-timeout 10 --max-time 120 --retry 3 --output "$work/$archive" "$url"
  if ! verified "$work/$archive"; then
    echo "$archive does not match its pinned SHA-256" >&2
    exit 1
  fi
  mv -f "$work/$archive" "$directory/$archive"
fi
tar -xzf "$directory/$archive" -C "$work" "$tool"
chmod 0755 "$work/$tool"
mv -f "$work/$tool" "$directory/$tool"
