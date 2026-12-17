#!/usr/bin/env bash
# Henter kildekoden til pakker som ikke har kildepakke på PyPI (IfcOpenShell er LGPL-3 og må følge med som kilde).
# Feiler aldri: det som ikke kan hentes, skrives i MANGLER.txt, så byggingen ikke stopper og ingen feilmelding sendes.
mappe="${1:-kildekode}"
mkdir -p "$mappe/github"
hent() { # repo, kandidat-tagger ...
  local repo="$1"; shift
  for tag in "$@"; do
    if gh api "repos/$repo/tarball/$tag" > "$mappe/github/$(basename "$repo")-$tag.tar.gz" 2>/dev/null \
       && [ -s "$mappe/github/$(basename "$repo")-$tag.tar.gz" ]; then
      echo "$repo $tag" >> "$mappe/github/HENTET.txt"; return 0
    fi
    rm -f "$mappe/github/$(basename "$repo")-$tag.tar.gz"
  done
  echo "$repo (prøvde: $*)" >> "$mappe/MANGLER.txt"
  return 0
}
hent IfcOpenShell/IfcOpenShell ifcopenshell-python-0.9.0 v0.9.0 ifcopenshell-python-0.9.0.post1 v0.9.0.post1
ls -la "$mappe/github" || true
exit 0
