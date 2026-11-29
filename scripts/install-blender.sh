#!/usr/bin/env bash
set -euo pipefail
version="$1"
[[ "$version" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || exit 2
series="${version%.*}"
archive="blender-${version}-linux-x64.tar.xz"
base="https://download.blender.org/release/Blender${series}"
dest="$(mktemp -d "${RUNNER_TEMP:-/tmp}/blender.XXXXXXXX")"
curl --fail --location --retry 3 --connect-timeout 30 "$base/$archive" -o "$dest/$archive"
curl --fail --location --retry 3 --connect-timeout 30 "$base/blender-${version}.sha256" -o "$dest/checksums"
(
  cd "$dest"
  awk -v name="$archive" '$2 == name || $2 == "*" name { print; found=1 } END { if (!found) exit 1 }' checksums > selected.sha256
  sha256sum -c selected.sha256
  tar -xf "$archive"
  rm "$archive"
)
bin="$dest/blender-${version}-linux-x64"
test -x "$bin/blender"
"$bin/blender" --version
echo "$bin" >> "$GITHUB_PATH"
