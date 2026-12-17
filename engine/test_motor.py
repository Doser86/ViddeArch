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
# steg 2
M.ny(); st = M.status(); e = st["etasjer"][0]["id"]; ty = {t["navn"]: t["id"] for t in st["typer"]}
pts = [(0, 0), (10, 0), (10, 7), (0, 7), (0, 0)]
v = [M.vegg(pts[i], pts[i + 1], e, ty["Yttervegg bindingsverk 198"])[0]["id"] for i in range(4)]
M.vegg((5, 0), (5, 7), e, ty["Innervegg 98"])
M.soyle((2, 3), e); M.bjelke((0, 3.5), (10, 3.5), e)
for tt in ("flatt", "pult", "valm"):
    M.tak([(0, 0), (10, 0), (10, 7), (0, 7)], e, tt)
tak = M.tak([(0, 0), (10, 0), (10, 7), (0, 7)], e, "saltak")[0]["id"]
M.tilpass_til_tak(v, tak)
M.trapp((6, 1), (6, 4.5), e); M.rekkverk([(6.6, 1), (6.6, 4.5)], e)
M.rom(M.finn_rom((2, 2), e), e, "Stue")
for n in ve.BIBLIOTEK:
    M.objekt(n, (1, 1), e, 90)
assert len(M.geometri(None)["elementer"]) >= 26
# steg 3: tegninger, ark, DXF/DWG
M.lagre_annotasjon(e, "maal", [(0, 0), (10, 0), (0, -2)])
M.lagre_snitt("Snitt A-A", (-1, 3.5), (11, 3.5))
d = tempfile.mkdtemp()
for td in M.tegninger():
    t = M.tegn(td)
    assert "<svg" in M.svg_ark(t, 100, "A3", {})
    M.dxf(t["prim"], os.path.join(d, "t.dxf"))
if M.dxf2dwg_sti():
    M.dwg(M.tegn(M.tegninger()[0])["prim"], os.path.join(d, "t.dwg"))
    assert os.path.getsize(os.path.join(d, "t.dwg")) > 1000
    print("DWG ok")
print("OK – motoren virker")
