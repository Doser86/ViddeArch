#!/usr/bin/env python3
# Røyktest for tegnemotoren: ny modell, vegger med hjørner, dekke, dør og vindu, angre, lagre og åpne igjen.
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import viddearch_engine as ve

M = ve.M
M.ny()
st = M.status()
e = st["etasjer"][0]["id"]
ty = {t["navn"]: t["id"] for t in st["typer"]}
vt = ty["Yttervegg bindingsverk 198"]
pts = [(0, 0), (8, 0), (8, 6), (0, 6), (0, 0)]
vegger = [M.vegg(pts[i], pts[i + 1], e, vt)[0]["id"] for i in range(4)]
M.dekke([(0, 0), (8, 0), (8, 6), (0, 6)], e, ty["Dekke betong 250"])
M.aapning(vegger[0], 2.0, 1.0, 2.1, 0.0, "dor")
M.aapning(vegger[0], 6.0, 1.2, 1.2, 0.9, "vindu")
g = M.geometri(None)
assert len(g["elementer"]) == 7, len(g["elementer"])
assert all(x["v"] for x in g["elementer"])
assert M.angre_en() and M.gjor_om_en()
sti = os.path.join(tempfile.mkdtemp(), "test.ifc")
M.lagre(sti)
M.aapne(sti)
assert len(M.geometri(None)["elementer"]) == 7
print("OK – motoren virker")
