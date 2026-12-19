#!/usr/bin/env python3
# Sjekker bruksanvisningen: alle språk har de samme kapitlene og avsnittene, de samme verktøykoblingene,
# og menynavn i fet skrift er de samme som appen bruker på det språket (fra src/i18n.ts).
import glob, os, re, sys

ROT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SPRAK = {"en": 0, "de": 1, "pl": 2}
s = open(os.path.join(ROT, "src/i18n.ts"), encoding="utf-8").read()
d = {}
for m in re.finditer(r'^\s*"((?:[^"\\]|\\.)*)":\s*\["((?:[^"\\]|\\.)*)",\s*"((?:[^"\\]|\\.)*)",\s*"((?:[^"\\]|\\.)*)"\]', s, re.M):
    d[m.group(1)] = (m.group(2), m.group(3), m.group(4))

def deler(tekst):
    av = re.findall(r"^## ", tekst, re.M)
    vk = re.findall(r"<!-- verktøy: ([^>]*)-->", tekst)
    fet = [x.strip() for b in re.findall(r"\*\*([^*]+)\*\*", tekst) for x in b.split(" → ")]
    return len(av), vk, fet

feil = 0
nb = {os.path.basename(f): open(f, encoding="utf-8").read() for f in sorted(glob.glob(os.path.join(ROT, "docs/bruksanvisning/nb/*.md")))}
for sp, i in SPRAK.items():
    for navn, tekst in nb.items():
        sti = os.path.join(ROT, "docs/bruksanvisning", sp, navn)
        if not os.path.exists(sti):
            print(f"{sp}/{navn}: mangler"); feil += 1; continue
        ov = open(sti, encoding="utf-8").read()
        a1, v1, f1 = deler(tekst)
        a2, v2, f2 = deler(ov)
        if a1 != a2:
            print(f"{sp}/{navn}: {a2} avsnitt, norsk har {a1}"); feil += 1
        if v1 != v2:
            print(f"{sp}/{navn}: verktøykoblingene er ulike"); feil += 1
        for term in f1:
            tr = d.get(term)
            if tr and tr[i] and tr[i] not in ov:
                print(f"{sp}/{navn}: «{term}» skal hete «{tr[i]}»"); feil += 1
print(f"{feil} avvik i bruksanvisningen")
sys.exit(1 if feil else 0)
