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

target="$directory/$tool-$version"
if [[ ! -x "$target" ]]; then
  work="$(mktemp -d)"
  trap 'rm -rf "$work"' EXIT
  curl --fail --silent --show-error --location --proto '=https' \
    --connect-timeout 10 --max-time 120 --retry 3 --output "$work/$archive" "$url"
  echo "$sha256  $work/$archive" | sha256sum --check --quiet
  tar -xzf "$work/$archive" -C "$work" "$tool"
  mkdir -p "$directory"
  install -m 0755 "$work/$tool" "$target"
fi
ln -sfn "$tool-$version" "$directory/$tool"
