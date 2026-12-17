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
# steg 4: skjema, mengder, elektro
M.ny(); st = M.status(); e = st["etasjer"][0]["id"]; ty = {t["navn"]: t["id"] for t in st["typer"]}
pts = [(0, 0), (8, 0), (8, 6), (0, 6), (0, 0)]
v = [M.vegg(pts[i], pts[i + 1], e, ty["Yttervegg bindingsverk 198"])[0]["id"] for i in range(4)]
M.dekke([(0, 0), (8, 0), (8, 6), (0, 6)], e, ty["Dekke betong 250"])
dor = M.aapning(v[0], 2.0, 1.0, 2.1, 0.0, "dor", ty["Ytterdør"])[0]["id"]
M.aapning(v[0], 6.0, 1.2, 1.2, 0.9, "vindu", ty["Vindu"])
mg = {r["id"]: r for r in M.mengder()["rader"]}
vm = mg[v[0]]["mengde"]
assert abs(vm["arealBrutto"] - vm["lengde"] * vm["hoyde"]) < 1e-6
assert abs((vm["arealBrutto"] - vm["arealNetto"]) - (1.0 * 2.1 + 1.2 * 1.2)) < 1e-6, vm
assert mg[v[0]]["ns3451"] == "231" and mg[dor]["ns3451"] == "234", (mg[v[0]]["ns3451"], mg[dor]["ns3451"])
dv = M.dorvindu()
assert any(m["felt"] == "Merke" for m in dv["mangler"])
M.sett_felt(dor, "merke", "YD-01")
assert next(r for r in M.dorvindu()["rader"] if r["id"] == dor)["merke"] == "YD-01"
k = M.lag_kurs("Kurs 1", None, 16, "PR 3G1,5")
p1 = M.elpunkt("stikkontakt", (1, 0.2), e)[0]["id"]
M.elpunkt("lampe", (4, 3), e)
kb = M.kabel([(1, 0.2), (4, 0.2), (4, 3)], e, "kabel", 2.3, k["id"])[0]["id"]
M.tilordne_kurs([p1], k["id"])
el = M.elektroliste()
assert el["kurser"][0]["punkter"]["stikkontakt"] == 1 and abs(el["kurser"][0]["kabel"] - 5.8) < 1e-6, el["kurser"]
plan = M.tegn(M.tegninger()[0])
assert any(p.get("lag") == "elektro" for p in plan["prim"])
r = M.skriv_mengder(True)
assert r["mengder"] >= 6 and r["ns3451"] >= 6, r
sti = os.path.join(tempfile.mkdtemp(), "s4.ifc"); M.lagre(sti); M.aapne(sti)
mg2 = {r["id"]: r for r in M.mengder()["rader"]}
assert mg2[v[0]]["kilde"]["arealNetto"] == "IFC" and abs(mg2[v[0]]["mengde"]["arealNetto"] - vm["arealNetto"]) < 1e-6
assert mg2[v[0]]["nsKilde"] == "IFC"
d = tempfile.mkdtemp()
M.excel(os.path.join(d, "l.xlsx"), [{"navn": "Mengder", "kolonner": ["A", "B"], "rader": [["x", 1.5]], "tall": [1]}])
pl = M.plan_xml(os.path.join(d, "p.xml"))
assert pl["aktiviteter"] >= 3, pl
print("Steg 4 ok:", r, pl["aktiviteter"], "aktiviteter")
# steg 5: referanse, kollisjoner, BCF, IDS, revisjoner
rf = M.legg_til_referanse(sti, None)
assert rf["antall"] > 5
k = M.kollisjoner("elektro", "alle", 0.002)
assert isinstance(k["kollisjoner"], list)
k2 = M.kollisjoner("alle", "ref:" + rf["id"], 0.002)
assert k2["kollisjoner"] and any(c["b"].startswith("ref:") or c["a"].startswith("ref:") for c in k2["kollisjoner"])
b = os.path.join(d, "k.bcf")
M.bcf_ut(b, [{"tittel": "Test", "ider": [v[0]], "punkt": [1, 1, 1]}])
assert M.bcf_inn(b)["saker"][0]["visninger"][0]["ider"] == [v[0]]
from ifctester import ids as _ids
spec = _ids.Ids(title="Krav"); sp = _ids.Specification(name="Dører har merke", ifcVersion=["IFC4"])
sp.applicability.append(_ids.Entity(name="IFCDOOR")); sp.requirements.append(_ids.Attribute(name="Tag", cardinality="required")); spec.specifications.append(sp)
spec.to_xml(os.path.join(d, "t.ids"))
r5 = M.ids_kontroll(os.path.join(d, "t.ids"))
assert r5["spesifikasjoner"][0]["gjelder"] == 1 and r5["spesifikasjoner"][0]["ok"], r5  # døren fikk merket YD-01 over
M.ids_html(os.path.join(d, "t.ids"), os.path.join(d, "r.html"))
M.lagre(os.path.join(d, "gammel.ifc"))
M.sett_navn(v[1], "Endret vegg")
M.elpunkt("stikkontakt", (5, 3), e)
df = M.sammenlign(os.path.join(d, "gammel.ifc"))
assert len(df["lagtTil"]) == 1 and any(x["id"] == v[1] for x in df["endret"]), df
print("Steg 5 ok:", len(k2["kollisjoner"]), "kollisjoner mot referansen")
# steg 6: VVS, energi, samarbeid
r6 = M.kanal([(1, 3), (3.5, 3), (3.5, 5)], e, "Tilluft", "rund", 0.16, hoyde=2.6)[0]
assert len(r6["ider"]) == 3
M.ventil((3.5, 5), e, "Tilluft", 60)
vl = M.vvsliste()
assert any(x["system"] == "Tilluft" and abs(x["lengde"] - 4.5) < 1e-6 for x in vl["strekk"]), vl["strekk"]
assert any(p.get("lag") == "vvs" for p in M.tegn(M.tegninger()[0])["prim"])
M.sett_felt(v[0], "uverdi", "0,18")
en = M.energigrunnlag()
assert abs(next(x for x in en["deler"] if x["id"] == v[0])["u"] - 0.18) < 1e-9
assert sum(1 for x in en["deler"] if x["del"] == "Yttervegg" and x["u"]) == 1  # bare veggen som ble endret
M.gbxml(os.path.join(d, "e.xml"))
import xml.dom.minidom; xml.dom.minidom.parse(os.path.join(d, "e.xml"))
fm = tempfile.mkdtemp()
M.samarbeid_koble(fm, "Anne")
B = ve.Modell(); B.samarbeid_koble(fm, "Bjørn")
w0 = B.f.by_type("IfcWall")[2].GlobalId
dB = B.aapning(w0, 2.0, 0.9, 2.1, 0.0, "dor")[0]["id"]
B.samarbeid_send("dør")
nyv = M.vegg((1, 1), (1, 4), e)[0]["id"]
w1 = M.f.by_type("IfcWall")[0].GlobalId
M.sett_navn(w1, "Annes vegg")
try:
    B.sett_navn(w1, "Bjørns vegg")
    raise AssertionError("Bjørn skulle ikke få endre en reservert vegg")
except PermissionError as ex:
    assert "Anne" in str(ex)
assert B.f.by_guid(w1).Name != "Bjørns vegg"
M.samarbeid_send("vegg")
gs = {x.GlobalId for x in M.f.by_type("IfcProduct")}
assert dB in gs and nyv in gs
M.samarbeid_frakoble()
M.sett_revisjoner([{"rev": "A", "dato": "1.12.2026", "tekst": "Første", "sign": "MH"}])
M.lagre_annotasjon(e, "sky", [(1, 1), (3, 1), (3, 2), (1, 2)], "A")
pl = M.tegn(M.tegninger()[0])
assert sum(1 for p in pl["prim"] if p.get("lag") == "rev") > 8
assert "Første" in M.svg_ark(pl, 50, "A3", {})
print("Steg 6 ok")
print("OK – motoren virker")
