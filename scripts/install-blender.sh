#!/usr/bin/env bash
set -euo pipefail
version="$1"
[[ "$version" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || exit 2
series="${version%.*}"
archive="blender-${version}-linux-x64.tar.xz"
cache="$PWD/.blender-cache"
mkdir -p "$cache"
verify() (
  cd "$cache"
  awk -v name="$archive" '$2 == name || $2 == "*" name { print; found=1 } END { if (!found) exit 1 }' checksums > selected.sha256 &&
  sha256sum -c selected.sha256
)
download() {
  local base="$1/release/Blender${series}"
  echo "Downloading from $base"
  curl --fail --location --retry 2 --retry-all-errors --connect-timeout 30 "$base/blender-${version}.sha256" -o "$cache/checksums" &&
  curl --fail --location --retry 2 --retry-all-errors --connect-timeout 30 "$base/$archive" -o "$cache/$archive" &&
  verify
}
if [[ ! -f "$cache/$archive" || ! -f "$cache/checksums" ]] || ! verify; then
  rm -f "$cache/$archive" "$cache/checksums" "$cache/selected.sha256"
  download https://mirror.blender.org || download https://download.blender.org || { echo "Unable to obtain verified Blender archive"; exit 1; }
fi
if [[ "${2:-}" == download-only ]]; then exit 0; fi
dest="$(mktemp -d "${RUNNER_TEMP:-/tmp}/blender.XXXXXXXX")"
tar -xf "$cache/$archive" -C "$dest"
bin="$dest/blender-${version}-linux-x64"
test -x "$bin/blender"
"$bin/blender" --version
echo "$bin" >> "$GITHUB_PATH"
