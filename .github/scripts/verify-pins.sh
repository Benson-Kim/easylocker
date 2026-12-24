#!/usr/bin/env bash
set -euo pipefail

status=0
checked=0
while read -r repository sha version; do
  tag="refs/tags/$version"
  listing="$(timeout 60 git ls-remote "https://github.com/$repository" "$tag" "$tag^{}")"
  actual="$(awk -v tag="$tag" '$2 == tag "^{}" { peeled = $1 } $2 == tag { plain = $1 }
    END { print (peeled ? peeled : plain) }' <<<"$listing")"
  if [[ "$actual" == "$sha" ]]; then
    echo "$repository $version matches $sha"
  else
    echo "$repository $version is ${actual:-missing}, but the pin is $sha" >&2
    status=1
  fi
  checked=$((checked + 1))
done
if ((checked == 0)); then
  echo "no pins to verify" >&2
  status=1
fi
exit "$status"
