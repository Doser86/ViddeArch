#!/usr/bin/env bash
# Samler lisenstekstene til all kopiert kode. Bruk: kilder/lisenser.sh <site-packages> > lisenser.txt
set -u
SP="${1:-python/lib/python3.12/site-packages}"
echo "Tredjepartskode kopiert inn i ViddeArch ($(date -u +%F))"; echo
shopt -s nullglob
for d in node_modules/*/ node_modules/@*/*/; do
  f=""
  for k in "$d"LICEN[CS]E* "$d"licen[cs]e* "$d"COPYING*; do f="$k"; break; done
  [ -n "$f" ] || continue
  echo "=================== ${d#node_modules/} ==================="; cat "$f"; echo
done
for f in "$SP"/*.dist-info/LICEN[CS]E* "$SP"/*.dist-info/COPYING* "$SP"/*.dist-info/licenses/*; do
  [ -f "$f" ] || continue
  echo "=================== ${f#"$SP"/} ==================="; cat "$f"; echo
done
exit 0
