import numpy as np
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
assert len([x for x in g["elementer"] if x["klasse"] != "IfcElementAssembly"]) == 7, len(g["elementer"])
assert len([x for x in g["elementer"] if x["klasse"] == "IfcElementAssembly"]) == 4, "stenderverket i hver vegg vises som én del i 3D"
assert all(x["v"] for x in g["elementer"])
assert M.angre_en() and M.gjor_om_en()
sti = os.path.join(tempfile.mkdtemp(), "test.ifc")
M.lagre(sti)
M.aapne(sti)
assert len([x for x in M.geometri(None)["elementer"] if x["klasse"] != "IfcElementAssembly"]) == 7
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
# egen DXF: skriv og les tilbake
_dx = os.path.join(d, "rundtur.dxf")
M.dxf(M.tegn(M.tegninger()[0])["prim"], _dx)
_ul = M.underlag(_dx)
assert _ul["type"] == "linjer" and _ul["antall"] > 20, _ul.get("antall")
print("DXF ok")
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

# ---- Steg 7: interiør, trapper, dokumentasjon, renovering, arealer, tilgjengelighet ----
M.ny()
e = M.etasjer()[0]["id"]
ty = {t["navn"]: t["id"] for t in M.status()["typer"]}
vv = [M.vegg(a, b, e, ty["Yttervegg bindingsverk 198"])[0]["id"] for a, b in [((0, 0), (5, 0)), ((5, 0), (5, 4)), ((5, 4), (0, 4)), ((0, 4), (0, 0))]]
M.aapning(vv[0], 1.0, 0.9, 2.1, 0, "dor", ty["Innerdør 9×21"])
M.aapning(vv[1], 1.5, 1.2, 1.2, 0.9, "vindu", ty["Vindu 12×12"])
rid = M.rom(M.finn_rom((2, 2), e), e, "Kjøkken", "101")[0]["id"]
M.sett_overflater([rid], {"gulv": "Parkett eik 14", "vegg": "Malt hvit", "himling": "Gips malt hvit", "list": "Gulvlist hvit 12 × 58"})
q = M.overflateliste()["rader"][0]["mengde"]
assert abs(q["gulv"] - 15.56) < 0.02 and abs(q["lister"] - (q["omkrets"] - 0.9)) < 0.01
assert abs(q["veggNetto"] - (q["veggBrutto"] - 0.9 * 2.1 - 1.2 * 1.2)) < 0.01
_nye = M.lag_belegg([rid])[0]["nye"]
assert len(_nye) == 3  # gulv, himling og gulvlist
_list = next(M.f.by_guid(g) for g in _nye if M.f.by_guid(g).PredefinedType == "SKIRTINGBOARD")
_L = __import__("ifcopenshell.util.element", fromlist=["x"]).get_pset(_list, "ViddeArch_Belegg")["Lengde"]
assert q["omkrets"] - 0.9 - 0.3 < _L < q["omkrets"] - 0.9  # listen stopper ved gerikten, litt utenfor døråpningen
opp = [d for d in M.tegninger() if d["type"] == "oppriss"]
assert len(opp) == 4 and M.tegn(opp[0])["prim"]
for b in __import__("bibliotek").BIBLIOTEK:
    pass
for pts, form in [([(0.5, 0.5), (3.5, 0.5)], "STRAIGHT_RUN_STAIR"), ([(0.5, 0.5), (3, 0.5), (3, 3)], "QUARTER_TURN_STAIR"), ([(0.5, 0.5), (3, 0.5), (3, 1.7), (0.5, 1.7)], "HALF_TURN_STAIR")]:
    r = M.trapp_lop(pts, e, 1.0)[0]
    assert r["form"] == form and abs(r["trinn"] * r["opptrinn"] - 3.0) < 1e-6
pl = M.tegn({"type": "plan", "etasje": e})
assert sum(1 for p in pl["prim"] if p.get("t") == "tekst" and "×" in str(p.get("tekst"))) >= 3
M.dekke([(0, 0), (5, 0), (5, 4), (0, 4)], e, None)
M.hull([(3.5, 2.5), (4.5, 2.5), (4.5, 3.5), (3.5, 3.5)], e)
assert M.nummerer("dor")["antall"] == 1 and M.alle("IfcDoor")[0].Tag == "D101"
M.sett_status([vv[3]], "DEMOLISH")
ny_plan = M.tegn({"type": "plan", "etasje": e, "renovering": "ny"})
assert not any(p.get("el") == vv[3] for p in ny_plan["prim"])
ar = M.arealer()
assert abs(ar["sum"]["BTA"] - 20.0) < 0.05 and abs(ar["sum"]["BRA"] - (5 - 2 * 0.2657) * (4 - 2 * 0.2657)) < 0.1
assert M.pipette(vv[0])["verktoy"] == "vegg"
M.ny_etasje("Plan 2", 3.0)
M.endre_etasje(M.etasjer()[1]["id"], kote=2.8)
assert abs(M._vegg_hoyde(M.f.by_guid(vv[0])) - 2.8) < 1e-6
M.lagre_annotasjon(e, "sone", [(2.5, 2.0)], "Ø1500")
M.objekt("Kjøleskap", (2.3, 1.8), e)
assert not M.sjekk_soner()["soner"][0]["ok"]
print("Steg 7 ok")

# ---- Steg 8: sjikt, norske krav, redigering, moduler og import ----
M.ny()
e = M.etasjer()[0]["id"]
e2 = M.etasjer()[1]["id"]
ty = {t["navn"]: t["id"] for t in M.status()["typer"]}
vv = [M.vegg(a, b, e, ty["Yttervegg bindingsverk 198"])[0]["id"] for a, b in [((0, 0), (6, 0)), ((6, 0), (6, 4)), ((6, 4), (0, 4)), ((0, 4), (0, 0))]]
M.aapning(vv[0], 1.0, 0.9, 2.1, 0, "dor", ty["Innerdør 9×21"])
M.aapning(vv[1], 1.5, 1.2, 1.2, 0.9, "vindu", ty["Vindu 12×12"])
p20 = M.tegn({"type": "plan", "etasje": e, "skala": 20})
p100 = M.tegn({"type": "plan", "etasje": e, "skala": 100})
assert sum(1 for p in p20["prim"] if p.get("lag") == "sjikt") > 8 and not any(p.get("lag") == "sjikt" for p in p100["prim"])
assert any(p.get("lag") == "skravur" for p in p20["prim"])
M.sett_prosjektinfo({"prosjekt": "Testhus", "eiendomsnr": "9999", "byggnr": "01", "nummerering": "norsk", "tiltak": "Nytt bygg"})
M.norske_etasjenavn()
assert [s["navn"] for s in M.etasjer()] == ["01", "02"]
assert M.tegningsnummer(M.tegninger()[0]).startswith("9999-01-01-A-20-")
rid = M.rom(M.finn_rom((3, 2), e), e, "Stue", "")[0]["id"]
M.nummerer_rom()
assert M.f.by_guid(rid).Name == "101"
assert "Tiltakets art" in M.svg_ark(p100, 100, "A3", M.tittelfelt(M.tegninger()[0], {}))
assert M.sjekk_norsk()["antall"]["feil"] == 0
r, _ = M.del_vegg(vv[0], (3, 0))
assert len(M.f.by_guid(vv[0]).HasOpenings) == 1 and len(M.f.by_guid(r["ny"]).HasOpenings) == 0
md = M.lag_modul(vv[1:] + [vv[0], r["ny"]], "Leilighet A")
k, _ = M.plasser_modul(md["id"], 0, 0, 0, e2)
assert len(M.alle("IfcWindow")) == 2 and len(M.alle("IfcDoor")) == 2
M.aapning(vv[2], 2.0, 1.2, 1.2, 0.9, "vindu", ty["Vindu 12×12"])
M.oppdater_moduler(md["id"])
assert len(M.alle("IfcWindow")) == 4
import tempfile as _tf, json as _js, struct as _st
vk = np.array([[x, y, z] for x in (0, 0.8) for y in (0, 0.6) for z in (0, 0.5)], np.float32)
fk = np.array([[0, 1, 3], [0, 3, 2], [4, 6, 7], [4, 7, 5]], np.uint32)
objsti = _tf.mktemp(suffix=".obj")
open(objsti, "w").write("".join(f"v {a} {b} {c}\n" for a, b, c in vk) + "".join(f"f {a + 1} {b + 1} {c + 1}\n" for a, b, c in fk))
ri, _ = M.importer(objsti, (2, 2), e, navn="Testobjekt")
assert M._mesh(M.f.by_guid(ri["nye"][0]))[0][:, 0].max() > 2.3
print("Steg 8 ok")
print("OK – motoren virker")

# ark med tegninger må kunne tegnes (feil i 0.72–0.108: målestokkteksten krasjet), og tegningslisten følger arkene
_e0 = M.etasjer()[0]["id"]
M.ny_layout("T10 Test plan", "A3", [{"tegning": "plan-" + _e0, "skala": 100}])
_L = M.layouter()["layouter"]
_L[-1]["tittelstil"] = "nummer"
M.sett_layouter(_L)
for _lay in M.layouter()["layouter"]:
    assert "<svg" in M.svg_layout(_lay["id"])["svg"]
_tl = M.tegn({"id": "liste-ark", "type": "liste"})
assert any(q.get("tekst") == "T10 Test plan" for q in _tl["prim"])
print("Ark og tegningsliste ok")

# attributter hentes fra et annet prosjekt (tekststiler, linjetyper, lagkombinasjoner), og like navn beholdes
import tempfile as _tf
_d = _tf.mkdtemp()
M.sett_linjetyper([{"navn": "Testgjerde", "monster": "3 1"}])
M.lagre_lagkombinasjon("Testkombi", ["A"])
M.lagre_prosjekt(_d + "/a.vidarch")
M.ny()
_inn = {k["id"]: k for k in M.attributter_i_fil(_d + "/a.vidarch")["kategorier"]}
assert "Testgjerde" in _inn["linjetyper"]["elementer"]
_r = M.hent_attributter(_d + "/a.vidarch", ["linjetyper", "lagkombinasjoner"])
assert _r["hentet"]["linjetyper"] == 1 and "Testkombi" in M.lagkombinasjoner()
assert any(x["navn"] == "Testgjerde" for x in M.linjetyper()["typer"])
print("Attributter ok")

# masterark: arkstørrelse, tittelstil og autotekst kommer fra masteren
_ms = M.sett_masterark([{"navn": "Testmaster", "ark": "A1", "tittelstil": "nummer", "tekster": [{"tekst": "{prosjekt} side {side}", "x": 25, "y": 17, "h": 3}]}])
_mid = _ms["master"][0]["id"]
M.ny_layout("M1 Master", "A3", [{"tegning": "plan-" + M.etasjer()[0]["id"], "skala": 100}], _mid)
_ml = M.layouter()["layouter"][-1]
assert _ml["ark"] == "A1" and _ml["master"] == _mid
_sv = M.svg_layout(_ml["id"])
assert _sv["ark"] == "A1" and " side " in _sv["svg"] and "{side}" not in _sv["svg"]
M.sett_masterark([])
assert not M.layouter()["layouter"][-1].get("master")
print("Masterark ok")

# kameraer og kamerabane lagres i prosjektet
M.sett_kameraer([{"navn": "Inngang", "pos": [-8, -10, 2], "mal": [3, 2, 1.5], "fov": 45}, {"pos": [14, -4, 3], "mal": [3, 2, 1.5]}], {"sekunder": 12, "fps": 25})
_k = M.kameraer()
assert len(_k["kameraer"]) == 2 and _k["bane"]["fps"] == 25 and _k["kameraer"][1]["navn"] == "Kamera 2"
try:
    M.sett_kameraer([{"pos": [0, 0], "mal": [0, 0, 0]}])
    raise AssertionError("ugyldig kamera ble godtatt")
except ValueError:
    pass
print("Kameraer ok")

# designalternativer: bare det aktive alternativet vises i geometri, plan og mengder
M.ny()
_e = M.etasjer()[0]["id"]
_w = M.vegg([0, 0], [6, 0], _e)[1]
_w = sorted(_w)[0]
_s = M.sett_designalternativer([{"navn": "Kjøkken", "alternativer": [{"navn": "Lukket"}, {"navn": "Åpent"}]}])[0]["sett"][0]
_a, _b = [x["id"] for x in _s["alternativer"]]
_k = M.legg_i_designalternativ([_w], _s["id"], _a, kopi=True)[0]["nye"][0]
M.legg_i_designalternativ([_w], _s["id"], _b)
assert M.skjult_alternativ(M.f.by_guid(_w)) and not M.skjult_alternativ(M.f.by_guid(_k))
assert not any(q.get("el") == _w for q in M.tegn_plan(_e)["prim"])
M.velg_designalternativ(_s["id"], _b)
assert not M.skjult_alternativ(M.f.by_guid(_w)) and M.skjult_alternativ(M.f.by_guid(_k))
assert not M.kollisjoner()["kollisjoner"] if isinstance(M.kollisjoner(), dict) and "kollisjoner" in M.kollisjoner() else True
print("Designalternativer ok")

# farger per del, inn/ut på dører, sjiktgrenser til festing
M.ny()
_e = M.etasjer()[0]["id"]
_ty = [x for x in M.typer() if x.get("klasse") == "IfcWallType" and len(x.get("lag") or []) > 2][0]
_vs = []
for _a, _b in (([0, 0], [8, 0]), ([8, 0], [8, 6]), ([8, 6], [0, 6]), ([0, 6], [0, 0])):
    _vs.append(M.vegg(_a, _b, _e, _ty["id"])[0]["id"])
_g = M.geometri([_vs[0]])["elementer"][0]
assert len(_g["sjikt"]) >= 3
M.sett_farge([_vs[0]], "Kledning tre", "#9b2d20")
assert any(m.get("overstyrt") for m in M.geometri([_vs[0]])["elementer"][0]["mat"])
_d = M.aapning(_vs[0], 3, 1.0, 2.1, 0.0)[0]["id"]
_s0 = M.egenskaper(_d)["slaar"]
_d2 = M.snu_aapninger([_d])[0]["ids"][0]
assert {_s0, M.egenskaper(_d2)["slaar"]} == {"inn", "ut"}
print("Farger, slagside og sjikt ok")

# kjøkken, garderobe og bad som parametriske deler; arbeidstegning med oppbygging og merker
M.ny()
_e = M.etasjer()[0]["id"]
_T = {t["navn"]: t["id"] for t in M.typer()}
for _a, _b in (([0, 0], [5, 0]), ([5, 0], [5, 4]), ([5, 4], [0, 4]), ([0, 4], [0, 0])):
    M.vegg(_a, _b, _e, _T["Yttervegg bindingsverk 198"])
_kr = M.kjokkenrad([0.3, 3.9], [4.6, 3.9], _e, param={"frontfarge": "Grønn"})[0]
assert _kr["antall"] >= 5 and abs(_kr["rest"]) < 0.31
_gr = M.garderoberad([4.9, 0.2], [4.9, 2.2], _e)[0]
assert _gr["lengde"] == 2.0
_wc = M.objekt("WC vegghengt", [1.4, 0.1], _e, 0)[0]["id"]
assert M.f.by_guid(_wc).is_a("IfcSanitaryTerminal") and M.innredning_data(M.f.by_guid(_wc))["art"] == "toalett_vegg"
M.endre_innredning(_kr["nye"][0], {"bredde": 0.4, "handtak": "Knott"})
assert abs(M.innredning_data(M.f.by_guid(_kr["nye"][0]))["bredde"] - 0.4) < 1e-9
M.sett_tegningsnivaa("arbeid")
M.lagre_snitt("A", [2.5, -2], [2.5, 6], 50.0, "snitt")
_sn = [t for t in M.tegninger() if t["type"] == "snitt"][0]
assert any(q.get("fet") and q["t"] == "tekst" and "Yttervegg" in q["tekst"] for q in M.tegn({**_sn, "skala": 50})["prim"])
print("Innredning og arbeidstegning ok")

# import av DWG/DXF fra produsenter: 2D-tegning blir objekt med plansymbol og løftet omriss
import tempfile as _tf2
from egen_dxf import DxfSkriver as _Dx
_dd = _tf2.mkdtemp()
_w = _Dx()
_w.polylinje([(0, 0), (600, 0), (600, 600), (0, 600)], lukket=True)
_w.sirkel((300, 300), 200)
_w.lagre(_dd + "/benk.dxf")
M.ny()
_e = M.etasjer()[0]["id"]
_iv = M.importer_forhandsvis(_dd + "/benk.dxf")
assert _iv["format"] == "dxf" and _iv["blokker"][0]["id"] == "*"
_ni = M.importer(_dd + "/benk.dxf", [1, 1], _e, ["*"], "Benk", 0.001, "z", 0, 0.9)[0]["nye"][0]
_mh = M._mesh(M.f.by_guid(_ni))
assert _mh and abs(float(_mh[0][:, 2].max() - _mh[0][:, 2].min()) - 0.9) < 0.01
assert M.plansymbol(M.f.by_guid(_ni))
_pl = M.tegn({"id": "p", "type": "plan", "etasje": _e, "skala": 50})
assert any(q.get("el") == _ni and q.get("lag") == "symbol" for q in _pl["prim"])
# egen DWG-leser mot eksempelfiler når de finnes (ikke i repoet)
import os as _os
for _v in ("2000", "2004", "2010", "2013", "2018"):
    _f = f"/tmp/dwgtest/lib/test/test-data/example_{_v}.dwg"
    if _os.path.exists(_f):
        from egen_dwg import les_dwg as _ld
        _r = _ld(_f)
        assert sum(1 for x in _r[2] if x["t"] == "linje" and len(x["p"]) == 2) >= 65
print("CAD-import ok")

# ACIS: sylinder (SAT) trianguleres med riktig areal
import acis as _acis
import numpy as _np
_SAT = """400 0 1 0
16 Autodesk AutoCAD 3 ASM 0
1 9.9999999999999995e-07 1e-10
body $-1 $1 $-1 $-1 #
lump $-1 $-1 $2 $0 #
shell $-1 $-1 $-1 $3 $-1 $1 #
face $-1 $4 $5 $2 $-1 $6 forward single #
face $-1 $7 $8 $2 $-1 $9 forward single #
loop $-1 $10 $11 $3 #
cone-surface $-1 0 0 0 0 0 1 1 0 0 1 I I 0 1 1 forward I I I I #
face $-1 $-1 $12 $2 $-1 $13 forward single #
loop $-1 $-1 $14 $4 #
plane-surface $-1 0 0 1 0 0 1 1 0 0 forward_v I I I I #
loop $-1 $-1 $15 $3 #
coedge $-1 $11 $11 $14 $16 reversed $5 $-1 #
loop $-1 $-1 $17 $7 #
plane-surface $-1 0 0 0 0 0 -1 1 0 0 forward_v I I I I #
coedge $-1 $14 $14 $11 $16 forward $8 $-1 #
coedge $-1 $15 $15 $17 $18 forward $10 $-1 #
edge $-1 $19 $19 $11 $20 forward #
coedge $-1 $17 $17 $15 $18 reversed $12 $-1 #
edge $-1 $21 $21 $15 $22 forward #
vertex $-1 $16 $23 #
ellipse-curve $-1 0 0 1 0 0 1 1 0 0 1 I I #
vertex $-1 $18 $24 #
ellipse-curve $-1 0 0 0 0 0 1 1 0 0 1 I I #
point $-1 1 0 1 #
point $-1 1 0 0 #
End-of-ACIS-data
"""
_T = _np.array(_acis.trianguler(*_acis.les_sat(_SAT)))
_A = 0.5 * _np.linalg.norm(_np.cross(_T[:, 1] - _T[:, 0], _T[:, 2] - _T[:, 0]), axis=1).sum()
assert abs(_A - 4 * _np.pi) < 0.2
print("ACIS ok")

# fargede fasader: kledningen får delens farge
M.ny()
_e = M.etasjer()[0]["id"]
_T = {t["navn"]: t["id"] for t in M.typer()}
_vv = [M.vegg(_a, _b, _e, _T["Yttervegg bindingsverk 198"])[0]["id"] for _a, _b in (([0, 0], [6, 0]), ([6, 0], [6, 4]), ([6, 4], [0, 4]), ([0, 4], [0, 0]))]
M.sett_farge(_vv, "Kledning tre", "#9b2d20")
M.sett_markorer(farger=True)
_fs = [t for t in M.tegninger() if t["type"] == "fasade"][0]
assert any(q.get("fyll") == "#9b2d20" for q in M.tegn({**_fs, "skala": 100})["prim"])
print("Fargede fasader ok")

# egne fylltyper i skravur og på materialer
M.ny()
_e = M.etasjer()[0]["id"]
M.sett_fylltyper([{"navn": "Testmur", "linjer": [{"vinkel": 0, "avstand": 50}, {"vinkel": 90, "avstand": 100, "strek": [50, 50]}]}])
from shapely.geometry import Polygon as _Pg
assert len(M.fyll_linjer(_Pg([(0, 0), (1, 0), (1, 1), (0, 1)]), "Testmur")) > 20
_T = {t["navn"]: t["id"] for t in M.typer()}
M.vegg([0, 0], [4, 0], _e, _T["Betongvegg 200"])
_n0 = sum(1 for q in M.tegn({"id": "p", "type": "plan", "etasje": _e, "skala": 20, "sjikt": "alltid"})["prim"] if q.get("lag") == "skravur")
M.sett_materialegenskaper("Betong B35 armert", {"fylltype": "Testmur"})
_n1 = sum(1 for q in M.tegn({"id": "p", "type": "plan", "etasje": _e, "skala": 20, "sjikt": "alltid"})["prim"] if q.get("lag") == "skravur")
assert _n1 > _n0
print("Fylltyper ok")

# Åpne dører/vinduer i 3D + detalj av vindu i snitt
import viddearch_engine as _ve
_K = _ve.KOMMANDOER
_e = M.status()["etasjer"][0]["id"]
_w = _K["vegg"]({"etasje": _e, "p1": [30, 0], "p2": [36, 0]})["id"]
_d = _K["aapning"]({"vegg": _w, "avstand": 1.5, "bredde": 1.0, "hoyde": 2.1})["id"]
_K["endreAapning"]({"id": _d, "apen": 90})
_dor = [x for x in M.f.by_type("IfcDoor")][-1]
import ifcopenshell.geom as _g
_st = _g.settings(); _st.set("use-world-coords", True)
_vs = _g.create_shape(_st, _dor).geometry.verts
assert min(_vs[1::3]) < -0.9, min(_vs[1::3])
_v = _K["aapning"]({"vegg": _w, "avstand": 4.0, "bredde": 1.0, "hoyde": 1.2, "brystning": 0.9, "art": "vindu"})["id"]
print("Åpne dører ok")

# Forkantbord og vindski som egne deler
_tk = M.tak([(50, 0), (58, 0), (58, 6), (50, 6)], M.status()["etasjer"][0]["id"], "saltak")[0]["id"]
_r = M.kantbord(_tk)[0]
assert set(_r["lengder"]) == {"Forkantbord", "Vindski"}, _r
_d = M.kantbord_data(M.f.by_guid(_tk))
assert _d["forkant"] and _d["vindski"], _d
_r = M.kantbord(_tk, forkant=True, vindski=False, forkant_hoyde=0.198)[0]
_d = M.kantbord_data(M.f.by_guid(_tk))
assert _d["vindski"] is None and abs(_d["forkant"]["hoyde"] - 0.198) < 1e-6
_mr = [r for r in M.mengder()["rader"] if r["id"] == _r["id"]][0]
assert abs(_mr["mengde"]["lengde"] - _r["lengder"]["Forkantbord"]) < 0.01, _mr
print("Forkantbord og vindski ok", _r["lengder"])

# Utvendig omramming, dører/vinduer rett inntil hverandre og paneltyper
import ifcopenshell.util.element as uel
import ifcopenshell.geom as _g2
_st2 = _g2.settings(); _st2.set("use-world-coords", True)
_ty = {t["navn"]: t["id"] for t in M.status()["typer"]}
_e0 = M.status()["etasjer"][0]["id"]
_wy = M.vegg([0, 40], [8, 40], _e0, _ty["Yttervegg bindingsverk 198"])[0]["id"]
_a1 = M.aapning(_wy, 2, 1.0, 1.2, 0.9, "vindu")[0]["id"]
_v1 = np.array(_g2.create_shape(_st2, M.f.by_guid(_a1)).geometry.verts).reshape(-1, 3)
assert _v1[:, 0].min() < 1.5 - 0.09, _v1[:, 0].min()  # 98 mm omramming utenfor åpningen
_a2 = M.aapning(_wy, 3.1, 1.2, 1.2, 0.9, "vindu")[0]["id"]
for _x in M.f.by_type("IfcWindow"):
    _vv = np.array(_g2.create_shape(_st2, _x).geometry.verts).reshape(-1, 3)
    if abs(_vv[:, 1].mean() - 40) < 1:
        assert not (_vv[:, 0].min() < 2.49 < _vv[:, 0].max() and _vv[:, 0].min() > 2.0), "omramming inn over nabovinduet"
M.sett_paneltype([_wy], "lektepanel")
_kl = M._kledning_for(_wy)
assert len(_kl) == 1
_kd = uel.get_pset(_kl[0], "ViddeArch_Kledning")
assert _kd["LmLekt"] > 0 and _kd["Areal"] < 24
_vk = np.array(_g2.create_shape(_st2, _kl[0]).geometry.verts).reshape(-1, 3)
assert _vk[:, 2].max() <= 3.0 + 1e-6 and _vk[:, 0].min() >= -1e-6
M.slett([_wy])
assert not M._kledning_for(_wy)
print("Omramming og paneltyper ok")

# Takutstyr, plater mellom bjelker, gulv på dekke, lys og UU-regler
_e1 = M.status()["etasjer"][0]["id"]
_tk2 = M.tak([(60, 0), (70, 0), (70, 7), (60, 7)], _e1, "saltak")[0]["id"]
assert M.snofangere(_tk2)[0]["konsoller"] > 10
M.skorstein([65, 2], _e1)
assert M.stigetrinn(_tk2)[0]["trinn"] >= 3
assert M.kassebord(_tk2)[0]["areal"] > 10
assert set(M.takutstyr_data(M.f.by_guid(_tk2))) == {"snofanger", "stigetrinn", "kassebord"}
_bj = [M.bjelke([80, y], [83, y], _e1, 0.048, 0.198, 0.3)[0]["id"] for y in (0, 0.6, 1.2)]
assert M.mellom_bjelker(_bj, "plate")[0]["felt"] == 2
assert M.mellom_bjelker(_bj, "kubbing", cc=0.9, tykkelse=0.048)[0]["antall"] >= 6
_dk = M.dekke([(90, 0), (96, 0), (96, 5), (90, 5)], _e1)[0]["id"]
M.gulv_paa_dekke([_dk], "Parkett eik 14")
assert M.gulv_data(M.f.by_guid(_dk))["areal"] > 25
M.slett([_dk])
assert not [c for c in M.f.by_type("IfcCovering") if (uel.get_pset(c, "ViddeArch_GulvPaaDekke") or {}).get("Dekke") == _dk]
_rk = [r for r in M.regelkontroll()["funn"]]
print("Takutstyr, mellom bjelker, gulv ok")

# Veggene følger taket når vinkelen endres, L-elementer i randsonen og hjelpelinjer
_e2 = M.status()["etasjer"][0]["id"]
_ps = [(100, 0), (108, 0), (108, 6), (100, 6), (100, 0)]
_vv = [M.vegg(list(_ps[i]), list(_ps[i + 1]), _e2)[0]["id"] for i in range(4)]
_tt = M.tak([(100, 0), (108, 0), (108, 6), (100, 6)], _e2, "saltak", 30)[0]["id"]
M.tilpass_til_tak([], _tt)
_zm = lambda g: np.array(_g2.create_shape(_st2, M.f.by_guid(g)).geometry.verts).reshape(-1, 3)[:, 2].max()
_z30 = max(_zm(g) for g in _vv)
_tt = M.endre_tak(_tt, vinkel=45)[0]["id"]
assert max(_zm(g) for g in _vv) > _z30 + 0.5
_dk2 = M.dekke([(110, 0), (118, 0), (118, 6), (110, 6)], _e2)[0]["id"]
assert M.l_elementer(_dk2)[0]["lengde"] == 28.0
M.sett_hjelpelinjer(_e2, [[0, 1, 5, 1]])
assert M.hjelpelinjer()[_e2] == [[0, 1, 5, 1]]
print("Takvegger, L-elementer og hjelpelinjer ok")

# Modellvisning: takutstyr slås av i tegningene
_tk3 = M.tak([(130, 0), (138, 0), (138, 6), (130, 6)], M.status()["etasjer"][0]["id"], "saltak")[0]["id"]
_sf = M.f.by_guid(M.snofangere(_tk3)[0]["id"])
assert M.mvo_kategori(_sf) == "takutstyr" and not M.skjult_lag(_sf)
M.sett_modellvisning(["takutstyr"])
assert M.skjult_lag(_sf)
M.sett_modellvisning([])
print("Modellvisning ok")

# Oversendelser
_ly = M.ny_layout("A99 Testark")
_lid = [l["id"] for l in M.layouter()["layouter"] if l["navn"] == "A99 Testark"][0]
_ov = M.ny_oversendelse("Ola Testesen", "Eksempel AS", "Til kommentar", [_lid])["oversendelse"]
assert _ov["ark"][0]["navn"] == "A99 Testark"
assert "<svg" in M.oversendelse_svg(_ov["id"])["svg"] and "Ola Testesen" in M.oversendelse_csv(_ov["id"])["csv"]
assert [a for a in M.ark_status()["ark"] if a["id"] == _lid][0]["sist"]["mottaker"] == "Ola Testesen"
print("Oversendelser ok")

# Punktsky: LAS og XYZ leses med egen kode
import struct as _struct, tempfile as _tf
_d = _tf.mkdtemp()
_n = 500
_hdr = bytearray(227); _hdr[0:4] = b"LASF"; _hdr[24] = 1; _hdr[25] = 2
_struct.pack_into("<H", _hdr, 94, 227); _struct.pack_into("<I", _hdr, 96, 227); _hdr[104] = 0; _struct.pack_into("<H", _hdr, 105, 20); _struct.pack_into("<I", _hdr, 107, _n)
_struct.pack_into("<3d", _hdr, 131, 0.01, 0.01, 0.01); _struct.pack_into("<3d", _hdr, 155, 0.0, 0.0, 0.0)
_rec = np.zeros(_n, dtype=[("x", "<i4"), ("y", "<i4"), ("z", "<i4"), ("r", "V8")]); _rec["x"] = np.arange(_n); _rec["z"] = 100
open(os.path.join(_d, "t.las"), "wb").write(bytes(_hdr) + _rec.tobytes())
_ps = M.les_punktsky(os.path.join(_d, "t.las"))
assert _ps["antall"] == _n and abs(_ps["maks"][0] - 4.99) < 0.01
open(os.path.join(_d, "t.xyz"), "w").write("1 2 3\n4 5 6\n")
assert M.les_punktsky(os.path.join(_d, "t.xyz"))["antall"] == 2
print("Punktsky ok")

# Analytisk konstruksjonsmodell
_e3 = M.status()["etasjer"][0]["id"]
_ty3 = {t["navn"]: t["id"] for t in M.status()["typer"]}
for _a, _b in (((140, 0), (148, 0)), ((148, 0), (148, 6))):
    M.vegg(list(_a), list(_b), _e3, _ty3["Yttervegg bindingsverk 198"])
M.bjelke([140, 3], [148, 3], _e3, 0.09, 0.36, 2.8)
_an = M.analytisk_modell()
assert _an["staver"] >= 1 and _an["flater"] >= 2 and _an["opplager"] >= 2, _an
_ag = M.analytisk_geometri()
assert len(_ag["staver"]) == _an["staver"]
assert M.f.by_type("IfcStructuralAnalysisModel")
M.fjern_analytisk_modell()
assert not M.f.by_type("IfcStructuralCurveMember")
print("Analytisk modell ok")

# Samarbeid: forespørsler, meldinger og farger per bruker
import json as _json
_sd = _tf.mkdtemp()
M.ny()
M.samarbeid_koble(_sd, "Ola Test")
_wid = M.vegg([0, 0], [5, 0], M.status()["etasjer"][0]["id"])[0]["id"]
M.samarbeid_send("første")
_r = _json.load(open(os.path.join(_sd, "reservasjoner.json")))
_r[_wid] = {"bruker": "Kari Test", "tid": "x"}
_json.dump(_r, open(os.path.join(_sd, "reservasjoner.json"), "w"))
assert M.samarbeid_be_om([_wid], "trenger veggen")["sendt"] == {"Kari Test": 1}
M.samarbeid_melding("Hei")
_ss = M.samarbeid_status()
assert _ss["meldinger"][-1]["tekst"] == "Hei" and "Kari Test" in _ss["farger"]
M.samarbeid_frakoble()
print("Samarbeid ok")

# DWG 2007: literal-tabellen er en ren omstokking for alle lengder
import egen_dwg as _ed
for _L in range(1, 100):
    _dst = bytearray()
    _ed._kopier_literal(bytes(range(_L)), 0, _L, _dst)
    assert len(_dst) == _L and sorted(_dst) == list(range(_L)), _L
_dst = bytearray(); _ed._kopier_literal(bytes(range(23)), 0, 23, _dst)
assert list(_dst[:7]) == [22, 21, 20, 16, 17, 18, 19]
print("DWG 2007 ok")

# grønne tak: torvtak og sedumtak, torvlist og regelkontroll for helning
_gt = M.tak([(200, 0), (208, 0), (208, 6), (200, 6)], M.status()["etasjer"][0]["id"], "saltak", 25)[0]["id"]
M.bruk_verktoytype(_gt, "tak", "Torvtak, sperretak 223")
_g = M.gront_tak(M.f.by_guid(_gt))
assert _g and _g["art"] == "torv" and abs(_g["tykkelse"] - 0.158) < 1e-3 and 2 < _g["last"] < 3, _g
_tl = M.torvlist(_gt)[0]
assert _tl["lengde"] > 15 and _tl["kroker"] >= 26, _tl
assert not [x for x in M.regelkontroll()["funn"] if x["id"].startswith("tak-torv") and _gt in x["ids"]]
M.endre_tak(_gt, vinkel=15)
_gt = [t.GlobalId for t in M.f.by_type("IfcRoof") if (M.tak_data(t) or {}).get("punkter", [[0]])[0][0] == 200][0]
assert "torvlist" in M.takutstyr_data(M.f.by_guid(_gt)), "torvlisten skal følge med når taket endres"
assert [x for x in M.regelkontroll()["funn"] if x["id"] == "tak-torv-slak" and _gt in x["ids"]]
_st = M.tak([(220, 0), (228, 0), (228, 6), (220, 6)], M.status()["etasjer"][0]["id"], "saltak", 22)[0]["id"]
M.bruk_verktoytype(_st, "tak", "Sedumtak, skrått, sperretak 223")
assert M.gront_tak(M.f.by_guid(_st))["art"] == "sedum"
assert [x for x in M.regelkontroll()["funn"] if x["id"] == "tak-sedum-bratt" and _st in x["ids"]]
try:
    M.torvlist(M.tak([(240, 0), (246, 0), (246, 5), (240, 5)], M.status()["etasjer"][0]["id"], "saltak")[0]["id"]); raise AssertionError("torvlist på vanlig tak skal avvises")
except ValueError:
    pass
print("Grønne tak ok")
# snitt gjennom torvtaket viser gresskravur i torvsjiktet
M.lagre_snitt("Snitt torv", (204, -2), (204, 8))
_td = [x for x in M.tegninger() if x.get("navn") == "Snitt torv" or x.get("tittel") == "Snitt torv"]
if _td:
    _p = M.tegn({**_td[0], "skala": 50})["prim"]
    assert any(q.get("lag") == "skravur" for q in _p)
print("Snitt torv ok")

# stenderverk: følger veggtypen, dører og vinduer, og fjernes med veggen
_sty = {t["navn"]: t["id"] for t in M.status()["typer"]}
_sw = M.vegg((300, 0), (306, 0), M.status()["etasjer"][0]["id"], _sty["Yttervegg bindingsverk 198"])[0]["id"]
_sd = M.aapning(_sw, 1.0, 0.9, 2.1, 0, "dor")[0]["id"]
M.aapning(_sw, 3.0, 1.2, 1.2, 0.9, "vindu")
M.stenderverk([_sw])
_sdat = M.stenderverk_data(M.f.by_guid(_sw))
assert _sdat["dimensjon"] == "48×198" and _sdat["stendere"] >= 14, _sdat
_navn = lambda: sorted(d.Name for a in M._stenderverk_for(M.f.by_guid(_sw)) for r in a.IsDecomposedBy for d in r.RelatedObjects)
assert {"Overligger", "Losholt", "Karmstender", "Dobbeltstender", "Kortstender", "Bunnsvill", "Toppsvill"} <= set(_navn())
_for = len(M._stenderverk_for(M.f.by_guid(_sw)))
M.stenderverk([_sw], 0.4)
assert M.stenderverk_data(M.f.by_guid(_sw))["stendere"] > _sdat["stendere"] and len(M._stenderverk_for(M.f.by_guid(_sw))) == _for == 1
M.slett([_sd])
assert "Overligger" in _navn() and _navn().count("Overligger") == 1, "stenderverket skal bygges på nytt når døren fjernes"
M.slett([_sw])
assert not [a for a in M.f.by_type("IfcElementAssembly") if (uel.get_pset(a, "ViddeArch_Stenderverk") or {}).get("Vegg") == _sw]
print("Stenderverk ok")

# sperrer: c/c langs takplanene, vekslinger og vekslingssperrer rundt takvindu, følger med når taket endres
_rt = M.tak([(400, 0), (408, 0), (408, 6), (400, 6)], M.status()["etasjer"][0]["id"], "saltak", 30, 0.35)[0]["id"]
M.bruk_verktoytype(_rt, "tak", "Saltak, takstein, sperretak 223")
M.takvindu(_rt, (404, 1.5), 0.78, 1.18)
_rt = [t.GlobalId for t in M.f.by_type("IfcRoof") if (M.tak_data(t) or {}).get("punkter", [[0]])[0][0] == 400][0]
_rs = M.sperrer(_rt)[0]
assert _rs["sperrer"] >= 30 and _rs["vekslinger"] == 2, _rs
M.endre_tak(_rt, vinkel=35)
_rt = [t.GlobalId for t in M.f.by_type("IfcRoof") if (M.tak_data(t) or {}).get("punkter", [[0]])[0][0] == 400][0]
assert M.sperre_data(M.f.by_guid(_rt)), "sperrene skal følge med når takvinkelen endres"
assert len(M._sperrer_for(_rt)) == 1
M.slett([_rt])
assert not [a for a in M.f.by_type("IfcElementAssembly") if (uel.get_pset(a, "ViddeArch_Sperrer") or {}).get("Tak") == _rt]
_vt = M.tak([(420, 0), (428, 0), (428, 6), (420, 6)], M.status()["etasjer"][0]["id"], "valm", 30, 0.35)[0]["id"]
M.bruk_verktoytype(_vt, "tak", "Saltak, takstein, sperretak 223")
M.sperrer(_vt)
_vn = [m.Name for a in M._sperrer_for(_vt) for r in a.IsDecomposedBy for m in r.RelatedObjects]
assert _vn.count("Gradsperre") == 4 and _vn.count("Mønebord") == 1, _vn
# ingen sperre skal stikke over takflaten: toppen av hver sperre ligger under takets overflate
_tv = float(M._mesh(M.f.by_guid(_vt))[0][:, 2].max())
assert all(float(M._mesh(m)[0][:, 2].max()) < _tv for a in M._sperrer_for(_vt) for r in a.IsDecomposedBy for m in r.RelatedObjects)
print("Sperrer ok")

# kappliste: stykkene fra stenderverk, gruppert, og bestilling i handelslengder
_kw = M.vegg((500, 0), (505, 0), M.status()["etasjer"][0]["id"], _sty["Yttervegg bindingsverk 198"])[0]["id"]
M.aapning(_kw, 2.0, 1.0, 1.2, 0.9, "vindu")
M.stenderverk([_kw])
_kl = M.kappliste()
_k198 = [b for b in _kl["bestilling"] if b["dimensjon"] == "48×198"][0]
assert _kl["stykker"] > 10 and _k198["brutto"] >= _k198["netto"] > 0 and 0 <= _k198["svinn"] < 40, _k198
assert sum(r["antall"] for r in _kl["rader"]) == _kl["stykker"]
assert "Handelslengde" in M.kappliste_csv()
_t, _sv, _l = M._bestilling([2.4, 2.4, 1.2, 1.2, 6.5])
assert _l == 6.5 and sum(_t.values()) >= 2, (_t, _sv, _l)
print("Kappliste ok")

# sløyfer og lekter i lektesjiktet, med i kapplista
_lt = M.tak([(600, 0), (608, 0), (608, 6), (600, 6)], M.status()["etasjer"][0]["id"], "saltak", 30, 0.35)[0]["id"]
M.bruk_verktoytype(_lt, "tak", "Saltak, takstein, sperretak 223")
_lr = M.lekter(_lt, 0.35)[0]
assert _lr["lekter"] >= 20 and _lr["sloyfer"] >= 26, _lr
assert any(b["dimensjon"] == "36×48" for b in M.kappliste()["bestilling"])
M.endre_tak(_lt, vinkel=35)
_lt = [t.GlobalId for t in M.f.by_type("IfcRoof") if (M.tak_data(t) or {}).get("punkter", [[0]])[0][0] == 600][0]
assert M.lekter_data(M.f.by_guid(_lt)), "lektene skal følge med når taket endres"
print("Lekter ok")

# stenderverk i gavlvegg tilpasset saltak: stenderne og toppsvillene følger takfallet
_gw = M.vegg((700, 0), (700, 6), M.status()["etasjer"][0]["id"], _sty["Yttervegg bindingsverk 198"], 6.0)[0]["id"]
_gt2 = M.tak([(700, 0), (708, 0), (708, 6), (700, 6)], M.status()["etasjer"][0]["id"], "saltak", 30, 0.35, 0.0)[0]["id"]
M.tilpass_til_tak([_gw], _gt2)
M.stenderverk([_gw])
_gm = [d for a in M._stenderverk_for(M.f.by_guid(_gw)) for r in a.IsDecomposedBy for d in r.RelatedObjects]
_hoy = [float(M._mesh(d)[0][:, 2].max()) for d in _gm if d.Name == "Stender"]
_bunn = float(M._mesh(M.f.by_guid(_gw))[0][:, 2].min())
assert max(_hoy) - _bunn > 4.0 and min(_hoy) - _bunn < 3.2, (_bunn, _hoy)
assert len([d for d in _gm if d.Name == "Toppsvill"]) >= 2
import stenderverk as _stv
assert _stv.overligger_hoyde(0.9) == 0.148 and _stv.overligger_hoyde(1.8) == 0.223 and _stv.overligger_hoyde(3.0) >= 0.27
print("Stenderverk i gavl ok")

# automatisk stenderverk i nye vegger med stendersjikt, av når brukeren fjerner det, og skjult i plan som standard
_aw = M.vegg((800, 0), (805, 0), M.status()["etasjer"][0]["id"], _sty["Yttervegg bindingsverk 198"])[0]["id"]
assert M.stenderverk_data(M.f.by_guid(_aw)), "nye vegger med bindingsverk skal få stenderverk automatisk"
M.fjern_stenderverk([_aw]); M.flytt([_aw], 0, 0.5)
assert not M.stenderverk_data(M.f.by_guid(_aw)), "fjernet stenderverk skal ikke komme tilbake av seg selv"
_m0 = [d for a in M.f.by_type("IfcElementAssembly") if uel.get_pset(a, "ViddeArch_Stenderverk") for r in a.IsDecomposedBy for d in r.RelatedObjects][0]
assert M.rammedel_skjult_2d(_m0)
M.sett_rammeverk(vis2d=True); assert not M.rammedel_skjult_2d(_m0); M.sett_rammeverk(vis2d=False)
print("Automatisk stenderverk ok")

# bjelkelag: automatisk i trebjelkelag, korteste spennretning, vekslinger rundt hull
_bd = M.dekke([(900, 0), (908, 0), (908, 5), (900, 5)], M.status()["etasjer"][0]["id"], _sty["Trebjelkelag 250"])[0]["id"]
_bdat = M.bjelkelag_data(M.f.by_guid(_bd))
assert _bdat and _bdat["bjelker"] >= 14 and _bdat["dimensjon"] == "48×223", _bdat
_bm = [m for a in M._bjelkelag_for(_bd) for r in a.IsDecomposedBy for m in r.RelatedObjects if m.Name == "Bjelke"]
_V = M._mesh(_bm[3])[0]
assert (_V[:, 1].max() - _V[:, 1].min()) > 4.5 and (_V[:, 0].max() - _V[:, 0].min()) < 0.06, "bjelkene skal spenne den korte veien"
M.hull([(903, 1.5), (904.1, 1.5), (904.1, 4), (903, 4)], M.status()["etasjer"][0]["id"])
_bd = [x.GlobalId for x in M.f.by_type("IfcSlab") if abs(float(M._mesh(x)[0][:, 0].min()) - 900) < 0.01][0]
assert M.bjelkelag_data(M.f.by_guid(_bd))["vekslinger"] == 2
# kubbing midt i spennet (5 m > 4 m): én rad mellom bjelkene, ikke inne i hullet
_bk = [m for a in M._bjelkelag_for(_bd) for r in a.IsDecomposedBy for m in r.RelatedObjects if m.Name == "Kubbing"]
_bdk = M.bjelkelag_data(M.f.by_guid(_bd))
assert _bdk["kubbinger"] == len(_bk) and 8 <= len(_bk) <= 14, (_bdk, len(_bk))
for _m in _bk:
    _V = M._mesh(_m)[0]
    assert 2.3 < float(_V[:, 1].mean()) < 2.7 and not (903 < float(_V[:, 0].mean()) < 904.1), "kubbing midt i spennet, utenfor hullet"
print("Kubbing i bjelkelag ok")
print("Bjelkelag ok")
_ew = M.vegg((1000, 0), (1006, 0), M.status()["etasjer"][0]["id"], _sty["Yttervegg bindingsverk 198"])[0]["id"]
M.aapning(_ew, 3.0, 1.8, 1.2, 0.9, "vindu")
_et = M.elementtegning(_ew)
assert _et["svg"].startswith("<svg") and "Kappliste" in _et["svg"] and "198×223" in _et["svg"], "overliggeren over 1800 mm skal være 223 høy"
assert _et["skjoterUtenStender"] == 0
M.stenderverk([_ew], 0.9)
assert M.elementtegning(_ew)["skjoterUtenStender"] >= 1, "plateskjøter uten stender skal merkes"
assert 200 < _et["vekt"] < 2000 and "Vekt ca." in _et["svg"], _et["vekt"]
print("Elementtegning ok")
_pl = M.plater()
assert any("Gips" in p["materiale"] and p["antall"] > 0 and p["brutto"] >= p["netto"] for p in _pl), _pl
assert "Plater" in M.kappliste_csv()
print("Plater ok")
# hjørner: stenderverket i to vegger som møtes skal ikke overlappe
from shapely.geometry import box as _box
_hp = [(1100, 0), (1106, 0), (1106, 4)]
_hw = [M.vegg(_hp[i], _hp[i + 1], M.status()["etasjer"][0]["id"], _sty["Yttervegg bindingsverk 198"])[0]["id"] for i in range(2)]
_hb = []
for _w in _hw:
    for _a in M._stenderverk_for(M.f.by_guid(_w)):
        for _m in _a.IsDecomposedBy[0].RelatedObjects:
            _V = M._mesh(_m)[0]
            _hb.append((_w, _box(_V[:, 0].min(), _V[:, 1].min(), _V[:, 0].max(), _V[:, 1].max()), _V[:, 2].min(), _V[:, 2].max()))
assert not [1 for i in range(len(_hb)) for j in range(i + 1, len(_hb)) if _hb[i][0] != _hb[j][0] and _hb[i][1].intersection(_hb[j][1]).area > 1e-5
            and min(_hb[i][3], _hb[j][3]) - max(_hb[i][2], _hb[j][2]) > 1e-3], "stenderverk kolliderer i hjørnet"
_hn = [m.Name for _w in _hw for a in M._stenderverk_for(M.f.by_guid(_w)) for m in a.IsDecomposedBy[0].RelatedObjects]
assert "Hjørnestender" in _hn, "veggen som går gjennom hjørnet skal ha spikerslag for den andre veggen"
print("Hjørner ok")
# spikerslag bak overskap: kommer automatisk når kjøkkenet tegnes langs veggen
_kv = M.vegg((1200, 0), (1206, 0), M.status()["etasjer"][0]["id"], _sty["Innervegg 98"], None, "midt")[0]["id"]
M.kjokkenrad((1200.6, 0.06), (1204.2, 0.06), M.status()["etasjer"][0]["id"])
_kn = [m.Name for a in M._stenderverk_for(M.f.by_guid(_kv)) for m in a.IsDecomposedBy[0].RelatedObjects]
assert _kn.count("Spikerslag") >= 8, _kn
print("Spikerslag ok")
# W-takstoler på saltak, i stedet for sperrer, og de følger med når takvinkelen endres
_tt3 = M.tak([(1300, 0), (1308, 0), (1308, 6), (1300, 6)], M.status()["etasjer"][0]["id"], "saltak", 30, 0.35)[0]["id"]
M.bruk_verktoytype(_tt3, "tak", "Saltak, takstein, sperretak 223")
_tr = M.takstoler(_tt3)[0]
assert _tr["takstoler"] >= 7 and not M._sperrer_for(_tt3), _tr
_tn = [m.Name for a in M._takstoler_for(_tt3) for m in a.IsDecomposedBy[0].RelatedObjects]
assert _tn.count("Diagonal") == 4 * _tr["takstoler"] and _tn.count("Undergurt") == _tr["takstoler"]
# gavlstiger bærer utstikket forbi gavlene: ytterbord på begge sider av mønet i begge ender, trinn utenfor gavlveggene
assert _tn.count("Gavlstige") == 4 and _tr["gavlstigetrinn"] == _tn.count("Gavlstigetrinn") >= 12, _tr
for _m in [m for a in M._takstoler_for(_tt3) for m in a.IsDecomposedBy[0].RelatedObjects if m.Name == "Gavlstigetrinn"]:
    _V = M._mesh(_m)[0]
    assert float(_V[:, 0].max()) < 1300.0 + 1e-3 or float(_V[:, 0].min()) > 1308.0 - 1e-3, "trinnene ligger i utstikket"
M.endre_tak(_tt3, vinkel=35)
_tt3 = [t.GlobalId for t in M.f.by_type("IfcRoof") if (M.tak_data(t) or {}).get("punkter", [[0]])[0][0] == 1300][0]
assert M.takstol_data(M.f.by_guid(_tt3)) and not M._sperrer_for(_tt3)
_bes = {(b["beslag"], b["kilde"]): b["antall"] for b in M.kappliste()["beslag"]}
assert _bes.get(("Forankringsbeslag for takstol", "Takstoler"), 0) >= 2 * _tr["takstoler"] and _bes.get(("Vinkelbeslag", "Takstoler"), 0) >= M.takstol_data(M.f.by_guid(_tt3))["gavlstigetrinn"] > 0, _bes
assert _bes.get(("Bjelkesko", "Bjelkelag"), 0) >= 4 and _bes.get(("Sperrebånd", "Sperrer"), 0) > 0, _bes
print("Takstoler ok")
# stendere i plan når det er slått på: treflate med kryss over veggsjiktene
M.sett_rammeverk(vis2d=True)
_pt = M.tegn({**[x for x in M.tegninger() if x.get("type") == "plan"][0], "skala": 20})["prim"]
assert any(q.get("fyll") == "#e8cfa4" for q in _pt)
M.sett_rammeverk(vis2d=False)
_pt = M.tegn({**[x for x in M.tegninger() if x.get("type") == "plan"][0], "skala": 20})["prim"]
assert not any(q.get("fyll") == "#e8cfa4" for q in _pt)
print("Stendere i plan ok")
# vinkelhus med valmtak: alle takflater får sperrer, med grader, møner og kilerenne
_lv = M.tak([(1400, 0), (1410, 0), (1410, 4), (1404, 4), (1404, 9), (1400, 9)], M.status()["etasjer"][0]["id"], "valm", 30, 0.35)[0]["id"]
M.bruk_verktoytype(_lv, "tak", "Saltak, takstein, sperretak 223")
M.sperrer(_lv)
_ln = [m.Name for a in M._sperrer_for(_lv) for m in a.IsDecomposedBy[0].RelatedObjects]
assert _ln.count("Sperre") >= 60 and _ln.count("Kilerennesperre") == 1 and _ln.count("Mønebord") >= 2 and _ln.count("Gradsperre") == 5, _ln.count("Sperre")
print("Vinkelhus ok")
# for langt spenn i bjelkelaget gir varsel
_ls = M.dekke([(1500, 0), (1510, 0), (1510, 6), (1500, 6)], M.status()["etasjer"][0]["id"], _sty["Trebjelkelag 250"])[0]["id"]
assert [x for x in M.regelkontroll()["funn"] if x["id"] == "bjelke-spenn" and _ls in x["ids"]], "6 m spenn med 48×223 skal varsles"
print("Bjelkespenn ok")
# lekter kommer automatisk på tak med lektesjikt, med avstand etter tekkingen
_at = M.lag_med_type(lambda: M.tak([(1600, 0), (1608, 0), (1608, 6), (1600, 6)], M.status()["etasjer"][0]["id"], "saltak", 30, 0.35), "tak", "Saltak, stålplater, sperretak 223")[0]["id"]
_ld = M.lekter_data(M.f.by_guid(_at))
assert _ld and abs(_ld["cc"] - 0.6) < 1e-6, _ld
print("Automatiske lekter ok")
_alle = M.elementtegninger()["sider"]
assert len(_alle) >= 4 and _alle[0]["nr"] == "V1" and "V1 – " in _alle[0]["svg"]
print("Alle elementtegninger ok")
# lekter i vegger: utvendig i luftespalten (stående for liggende kledning, liggende for stående), installasjonslekter inne
_lw = M.vegg((1700, 0), (1706, 0), M.status()["etasjer"][0]["id"], _sty["Yttervegg bindingsverk 198 + 48 installasjon"])[0]["id"]
_lc = lambda: [m.Name for a in M._stenderverk_for(M.f.by_guid(_lw)) for r in a.IsDecomposedBy for m in r.RelatedObjects]
assert _lc().count("Lekt utvendig") >= 10 and _lc().count("Installasjonslekt") >= 4
_staende = lambda: [m for a in M._stenderverk_for(M.f.by_guid(_lw)) for r in a.IsDecomposedBy for m in r.RelatedObjects if m.Name == "Lekt utvendig"]
_V = M._mesh(_staende()[0])[0]
assert (_V[:, 2].max() - _V[:, 2].min()) > 2.0, "liggende kledning: lektene står"
M.sett_paneltype([_lw], "staende_dobbeltfals")
_V = M._mesh(_staende()[0])[0]
assert (_V[:, 2].max() - _V[:, 2].min()) < 0.1, "stående kledning: lektene ligger"
print("Lekter i vegg ok")
M.sett_rammeverk(vis2d=True)
_pt = M.tegn({**[x for x in M.tegninger() if x.get("type") == "plan"][0], "skala": 50})["prim"]
assert any(q.get("t") == "tekst" and str(q.get("tekst", "")).startswith("V") and str(q["tekst"])[1:].isdigit() for q in _pt)
assert any(q.get("t") == "tekst" and " c/c " in str(q.get("tekst", "")) and "×" in str(q.get("tekst", "")) for q in _pt), "bjelkelagssymbol i planen"
M.sett_rammeverk(vis2d=False)
print("Veggnumre ok")
_iso = M.isolasjon()
assert any(x["tykkelse"] == 198 and x["netto"] > 0 and x["plater"] > 0 for x in _iso), _iso
assert "Mineralull" in M.kappliste_csv()
print("Isolasjon ok")
_hd = M.dekke([(1800, 0), (1806, 0), (1806, 4), (1800, 4)], M.status()["etasjer"][0]["id"], _sty["Etasjeskille tre med lydhimling"])[0]["id"]
assert [m for a in M._bjelkelag_for(_hd) for m in a.IsDecomposedBy[0].RelatedObjects].__len__() > 0
assert sum(1 for a in M._bjelkelag_for(_hd) for m in a.IsDecomposedBy[0].RelatedObjects if m.Name == "Himlingslekt") >= 6
print("Himlingslekter ok")
_kx = os.path.join(tempfile.mkdtemp(), "k.xlsx")
M.kappliste_excel(_kx)
import zipfile as _zf
assert "xl/worksheets/sheet1.xml" in _zf.ZipFile(_kx).namelist()
print("Kappliste Excel ok")
_rd = M.dekke([(1900, 0), (1908, 0), (1908, 4), (1900, 4)], M.status()["etasjer"][0]["id"], _sty["Trebjelkelag 250"])[0]["id"]
_b0 = M.bjelkelag_data(M.f.by_guid(_rd))["bjelker"]
M.bjelkelag(_rd, None, True)
assert M.bjelkelag_data(M.f.by_guid(_rd))["roter"] and M.bjelkelag_data(M.f.by_guid(_rd))["bjelker"] < _b0, "snudd: færre, lengre bjelker"
print("Snu bjelkelag ok")
_rpl = M.rammeplan(_rd)
assert _rpl["svg"].startswith("<svg") and "Bjelkelagsplan" in _rpl["svg"]
print("Rammeplan ok")
assert M.bygg_rammeverk_paa_nytt()[0]["bygget"] >= 5
print("Bygg på nytt ok")
# lange sperrer varsles (tak 14 m dypt, 48×223 sperrer)
_lt = M.lag_med_type(lambda: M.tak([(1700, 0), (1712, 0), (1712, 14), (1700, 14)], M.status()["etasjer"][0]["id"], "saltak", 40, 0.35), "tak", "Saltak, takstein, sperretak 223")
_lt = _lt[0]["id"] if isinstance(_lt, tuple) else _lt["id"]
assert [x for x in M.regelkontroll()["funn"] if x["id"] == "sperre-spenn" and _lt in x["ids"]], "lange sperrer skal varsles"
print("Sperrespenn ok")
# høye stendere i bærevegg varsles, men ikke i en vanlig innervegg
_e0 = M.status()["etasjer"][0]["id"]
_hb = M.vegg((1800, 0), (1804, 0), _e0, _sty["Bærevegg tre 98"], 3.6)[0]["id"]
_hi = M.vegg((1810, 0), (1814, 0), _e0, _sty["Innervegg 98"], 3.6)[0]["id"]
M.stenderverk([_hb, _hi])
_fh = [x for x in M.regelkontroll()["funn"] if x["id"] == "stender-hoyde"]
assert _fh and _hb in _fh[0]["ids"] and _hi not in _fh[0]["ids"], _fh
print("Stenderhøyde ok")
_kv = M.kappliste()
assert _kv["volum"] > 0 and abs(_kv["vekt"] - sum(b["vekt"] for b in _kv["bestilling"])) <= len(_kv["bestilling"]), (_kv["volum"], _kv["vekt"])
_b = next(b for b in _kv["bestilling"] if b["dimensjon"] == "48×198")
assert abs(_b["volum"] - 0.048 * 0.198 * _b["brutto"]) < 0.002
print("Kappliste volum ok")
_el = M.elementliste()
assert _el and _el[0]["nr"] == "V1" and all(e["lengde"] > 0 and e["hoyde"] > 0 for e in _el), _el[:2]
assert any(a["navn"] == "Elementer" for a in __import__("kappliste").kappliste_ark(M.kappliste()))
print("Elementliste ok")
# elementskjøter: 14 m vegg deles i elementer på høyst 6 m, aldri i en åpning
_lw = M.vegg((1900, 0), (1914, 0), M.status()["etasjer"][0]["id"], _sty["Yttervegg bindingsverk 198"])[0]["id"]
M.aapning(_lw, 5.4, 1.2, 1.2, 0.9, "vindu")
M.sett_rammeverk(maks_element=6)
_ld = M.stenderverk_data(M.f.by_guid(_lw))
assert len(_ld["skjoter"]) == 2 and all(not (4.8 - 0.1 < s_ < 6.0 + 0.1) for s_ in _ld["skjoter"]), _ld["skjoter"]
_gr = [0.0] + _ld["skjoter"] + [14.0]
assert all(c - a <= 6.01 for a, c in zip(_gr, _gr[1:]))
_svl = [_m for _r in M._stenderverk_for(M.f.by_guid(_lw))[0].IsDecomposedBy for _m in _r.RelatedObjects if _m.Name == "Bunnsvill"]
assert len(_svl) >= 3, len(_svl)
# ingen stendere overlapper hverandre ved skjøtene (elementstendere går klar av karmstenderne)
_st = sorted((float(M._mesh(_m)[0][:, 0].min()), float(M._mesh(_m)[0][:, 0].max())) for _r in M._stenderverk_for(M.f.by_guid(_lw))[0].IsDecomposedBy
             for _m in _r.RelatedObjects if _m.Name in ("Stender", "Elementstender", "Karmstender", "Hjørnestender"))
assert all(q[0] >= p[1] - 1e-4 for p, q in zip(_st, _st[1:])), [(p, q) for p, q in zip(_st, _st[1:]) if q[0] < p[1] - 1e-4]
assert sum(1 for e in M.elementliste() if e["id"] == _lw) == 3
assert "Elementskjøt" in M.elementtegning(_lw)["svg"]
M.angre_en()
assert not M.stenderverk_data(M.f.by_guid(_lw))["skjoter"]
# installasjonslektene (liggende) deles ved skjøtene
_iw = M.vegg((2000, 0), (2014, 0), M.status()["etasjer"][0]["id"], _sty["Yttervegg bindingsverk 198 + 48 installasjon"])[0]["id"]
M.sett_rammeverk(maks_element=6)
_il = [float(M._mesh(_m)[0][:, 0].max() - M._mesh(_m)[0][:, 0].min()) for _r in M._stenderverk_for(M.f.by_guid(_iw))[0].IsDecomposedBy for _m in _r.RelatedObjects if _m.Name == "Installasjonslekt"]
assert _il and max(_il) <= 6.05, max(_il)
M.sett_rammeverk(maks_element=0)
print("Elementskjøter ok")
_mp = M.montasjeplan()["sider"]
assert _mp and all(x["svg"].startswith("<svg") and "Montasjeplan" in x["svg"] and "Tyngste element" in x["svg"] for x in _mp)
print("Montasjeplan ok")
# stenderverk i buet vegg: radielle stendere og sviller i korte rette stykker, inne i veggen
_bw = M.buet_vegg((2100, 0), (2103, 2), (2106, 0), M.status()["etasjer"][0]["id"], _sty["Yttervegg bindingsverk 198"])[0]["id"]
_bd = M.stenderverk_data(M.f.by_guid(_bw))
assert _bd and _bd["stendere"] >= 10, _bd
_zz = [z for _r in M._stenderverk_for(M.f.by_guid(_bw))[0].IsDecomposedBy for _m in _r.RelatedObjects for z in M._mesh(_m)[0][:, 2]]
_wz = M._mesh(M.f.by_guid(_bw))[0][:, 2]
assert min(_zz) >= _wz.min() - 1e-6 and max(_zz) <= _wz.max() + 1e-6
M.elementtegninger(); M.montasjeplan(); M.kappliste()
_bw = M.endre_bueradius(_bw, 5.0)[0]["id"]
assert M.stenderverk_data(M.f.by_guid(_bw))["stendere"] != _bd["stendere"], "stenderverket følger ny radius"
# vindu og dør i buet vegg: åpningen står der den skal langs buen, og stenderverket får karm og overligger
_bv = M.aapning(_bw, 3.0, 1.0, 1.2, 0.9, "vindu")[0]["id"]
M.aapning(_bw, 8.0, 0.9, 2.1, 0, "dor")
_ai = sorted((round(a_, 2), round(c_, 2)) for _e, a_, c_ in M._aapninger_i_vegg(M.f.by_guid(_bw)))
assert _ai == [(2.5, 3.5), (7.55, 8.45)], _ai
from collections import Counter as _C
_bn = _C(m.Name for r in M._stenderverk_for(M.f.by_guid(_bw))[0].IsDecomposedBy for m in r.RelatedObjects)
assert _bn["Overligger"] == 2 and _bn["Karmstender"] == 4 and _bn["Losholt"] == 1, _bn
_bi = M.buet_vegg((2200, 0), (2203, 2), (2206, 0), M.status()["etasjer"][0]["id"], _sty["Yttervegg bindingsverk 198 + 48 installasjon"])[0]["id"]
_bn2 = _C(m.Name for r in M._stenderverk_for(M.f.by_guid(_bi))[0].IsDecomposedBy for m in r.RelatedObjects)
assert _bn2["Lekt utvendig"] >= 10 and _bn2["Installasjonslekt"] >= 10, _bn2
print("Buet stenderverk ok")
# trevirke i takopplett: kommer automatisk når hovedtaket har sperrer, følger endringer, fjernes med opplettet
_ot = M.lag_med_type(lambda: M.tak([(2300, 0), (2310, 0), (2310, 8), (2300, 8)], M.status()["etasjer"][0]["id"], "saltak", 40, 0.35), "tak", "Saltak, takstein, sperretak 223")
_ot = _ot[0]["id"] if isinstance(_ot, tuple) else _ot["id"]
_og = M.takopplett((2305, 1.0), _ot, fronthoyde=1.4)[0]["id"]
_od = M.opplettsverk_data(_og)
assert _od and _od["deler"] >= 15, _od
_on = _C(m.Name for a in M._opplettsverk_for(_og) for r in a.IsDecomposedBy for m in r.RelatedObjects)
assert _on["Sperre"] >= 4 and _on["Karmstender"] == 2 and _on["Overligger"] == 1 and _on["Kortstender"] >= 1, _on
assert any(k == "Takopplett" for k, *_x in M._kappdeler())
# sperrene står parvis (samme rytme fra fronten på begge takflatene), og trevirket går klar av vinduet
_sy = sorted(round(float(M._mesh(m)[0][:, 1].mean()), 2) for a in M._opplettsverk_for(_og) for r in a.IsDecomposedBy for m in r.RelatedObjects if m.Name == "Sperre")
assert all(_sy.count(y) % 2 == 0 for y in set(_sy)), _sy
_vw = [w for w in M.f.by_type("IfcWindow") if M._opplett_gruppe(w.GlobalId) is not None and M._opplett_gruppe(w.GlobalId).GlobalId == _og]
if _vw:
    _lo, _hi = M._mesh(_vw[0])[0].min(0), M._mesh(_vw[0])[0].max(0)
    for a in M._opplettsverk_for(_og):
        for r in a.IsDecomposedBy:
            for m in r.RelatedObjects:
                _V = M._mesh(m)[0]
                assert not (np.minimum(_hi, _V.max(0)) - np.maximum(_lo, _V.min(0)) > 0.002).all(), m.Name
_og2 = M.endre_takopplett(_og, bredde=2.0)[0]["id"]
assert not M._opplettsverk_for(_og) and M.opplettsverk_data(_og2), "trevirket følger det nye opplettet"
M.slett_takopplett(_og2)
assert not M._opplettsverk_for(_og2)
print("Opplettsverk ok")
# opplett for nær en grat: feilmeldingen sier hvor langt det må flyttes, og flyttet dit går det
_vt = M.lag_med_type(lambda: M.tak([(2400, 0), (2410, 0), (2410, 8), (2400, 8)], M.status()["etasjer"][0]["id"], "valm", 35, 0.35), "tak", "Saltak, takstein, sperretak 223")
_vt = _vt[0]["id"] if isinstance(_vt, tuple) else _vt["id"]
try:
    M.takopplett((2403.5, 1.0), _vt, fronthoyde=1.2, bredde=2.0)
    raise AssertionError("skulle feilet")
except ValueError as _x:
    import re as _re
    _mm = _re.search(r"minst (\d+) mm", str(_x))
    assert _mm, str(_x)
M.takopplett((2403.5 + int(_mm.group(1)) / 1000, 1.0), _vt, fronthoyde=1.2, bredde=2.0)
print("Opplett ved grat ok")

# N-takstoler på pulttak, under taket
_pt = M.lag_med_type(lambda: M.tak([(2500, 0), (2508, 0), (2508, 6), (2500, 6)], M.status()["etasjer"][0]["id"], "pult", 15, 0.35), "tak", "Saltak, takstein, sperretak 223")
_pt = _pt[0]["id"] if isinstance(_pt, tuple) else _pt["id"]
_pr = M.takstoler(_pt)[0]
assert _pr["takstoler"] >= 5, _pr
_pn = _C(m.Name for a in M._takstoler_for(_pt) for r in a.IsDecomposedBy for m in r.RelatedObjects)
assert _pn["Overgurt"] == _pn["Undergurt"] == _pn["Stender"] == _pr["takstoler"] and _pn["Diagonal"] >= _pr["takstoler"], _pn
assert _pn["Gavlstige"] == 2 and _pn["Gavlstigetrinn"] == _pr["gavlstigetrinn"] >= 10, (_pn, _pr)
_tz = M._mesh(M.f.by_guid(_pt))[0][:, 2].max()
assert max(M._mesh(m)[0][:, 2].max() for a in M._takstoler_for(_pt) for r in a.IsDecomposedBy for m in r.RelatedObjects) <= _tz + 1e-6
print("Pulttakstoler ok")
# sperresymbol i planen (én pil per takflate) når trevirket vises i 2D
M.sett_rammeverk(vis2d=True)
_sp = [q for tg in M.tegninger() if tg.get("type") == "plan" for q in M.tegn({**tg, "skala": 100})["prim"] if q.get("t") == "tekst" and " c/c " in str(q.get("tekst", ""))]
assert len(_sp) >= 2, len(_sp)
M.sett_rammeverk(vis2d=False)
print("Sperresymbol ok")
M.sett_rammeverk(vis2d=True)
_ts = [q for tg in M.tegninger() if tg.get("type") == "plan" for q in M.tegn({**tg, "skala": 100})["prim"] if q.get("t") == "tekst" and "takstoler c/c" in str(q.get("tekst", ""))]
assert _ts, "takstolsymbol i planen"
M.sett_rammeverk(vis2d=False)
print("Takstolsymbol ok")
# eldre filer: én stor materialkobling for alt trevirket deles i mindre biter ved lasting (samme betydning)
import ifcopenshell.guid as _ig
from collections import defaultdict as _dd
_gm = _dd(list)
for _r in list(M.f.by_type("IfcRelAssociatesMaterial")):
    if _r.RelatedObjects and all(o.is_a("IfcMember") for o in _r.RelatedObjects):
        _gm[_r.RelatingMaterial.id()] += list(_r.RelatedObjects)
        M.f.remove(_r)
for _mid, _ro in _gm.items():
    M.f.createIfcRelAssociatesMaterial(_ig.new(), None, None, None, _ro, M.f.by_id(_mid))
assert max(len(r.RelatedObjects) for r in M.f.by_type("IfcRelAssociatesMaterial")) > 400
M._del_store_materialkoblinger()
assert max(len(r.RelatedObjects) for r in M.f.by_type("IfcRelAssociatesMaterial") if any(o.is_a("IfcMember") for o in r.RelatedObjects)) <= 400
assert all(uel.get_material(m) is not None for m in M.f.by_type("IfcMember"))
print("Materialkoblinger ok")
# endres c/c i materialet, følger stenderverket med (vegger uten egen c/c) – i et nytt, lite prosjekt
M.ny()
_sty = {t["navn"]: t["id"] for t in M.status()["typer"]}
_mw = M.vegg((2600, 0), (2606, 0), M.status()["etasjer"][0]["id"], _sty["Yttervegg bindingsverk 198"])[0]["id"]
_mw2 = M.vegg((2610, 0), (2616, 0), M.status()["etasjer"][0]["id"], _sty["Yttervegg bindingsverk 198"])[0]["id"]
M.stenderverk([_mw2], 0.3)
_n0 = M.stenderverk_data(M.f.by_guid(_mw))["stendere"]
_mn = "Bindingsverk C24 48×198 c/c 600 + mineralull"
_mr = dict(M._mat_data(next(x for x in M.f.by_type("IfcMaterial") if x.Name == _mn))["ramme"])
_mr["cc"] = 0.4
M.sett_materialegenskaper(_mn, {"ramme": _mr})
_d1 = M.stenderverk_data(M.f.by_guid(_mw))
assert _d1["stendere"] > _n0 and abs(_d1["cc"] - 0.4) < 1e-9, (_n0, _d1)
assert abs(M.stenderverk_data(M.f.by_guid(_mw2))["cc"] - 0.3) < 1e-9, "egen c/c beholdes"
_mr["cc"] = 0.6
M.sett_materialegenskaper(_mn, {"ramme": _mr})
print("Material-c/c ok")
# lydvegg med doble stendere: én rad i hvert stendersjikt, ingen «installasjonslekter» i det indre stendersjiktet
_lv = M.vegg((2700, 0), (2704, 0), M.status()["etasjer"][0]["id"], _sty["Lydvegg, doble stendere 2 × 70"])[0]["id"]
_la = M._stenderverk_for(M.f.by_guid(_lv))
assert len(_la) == 2, len(_la)
_ly = sorted({round(float(M._mesh(m)[0][:, 1].mean()), 3) for x in _la for r in x.IsDecomposedBy for m in r.RelatedObjects if m.Name == "Stender"})
assert len(_ly) == 2, _ly
assert not any(m.Name == "Installasjonslekt" for x in _la for r in x.IsDecomposedBy for m in r.RelatedObjects)
_ld2 = M.stenderverk_data(M.f.by_guid(_lv))
assert _ld2["dimensjon"].startswith("2 × ") and _ld2["stendere"] >= 14, _ld2
print("Doble stendere ok")
# dobbel bjelke under en vegg som står på bjelkelaget parallelt med bjelkene; borte igjen når veggen slettes
M.ny()
_sty = {t["navn"]: t["id"] for t in M.status()["typer"]}
_e2 = M.status()["etasjer"][1]["id"]
_dd = M.dekke([(0, 0), (8, 0), (8, 4), (0, 4)], _e2, _sty["Trebjelkelag 250"])[0]["id"]
_bx = lambda: sorted(round(float(M._mesh(m)[0][:, 0].mean()), 3) for a in M._bjelkelag_for(_dd) for r in a.IsDecomposedBy for m in r.RelatedObjects if m.Name == "Bjelke")
_n0 = len(_bx())
_vw = M.vegg((3.0, 0.2), (3.0, 3.8), _e2, _sty["Innervegg 98"])[0]["id"]
_x1 = _bx()
assert len(_x1) == _n0 + 1 and any(abs(a - b - 0.048) < 0.002 for a, b in zip(_x1[1:], _x1)), _x1
M.slett([_vw])
assert len(_bx()) == _n0
print("Dobbel bjelke under vegg ok")
# kubbing bak liggende plateskjøt når veggen er høyere enn de lengste gipsplatene (3,0 m)
_kh = M.vegg((0, 30), (6, 30), M.status()["etasjer"][0]["id"], _sty["Yttervegg bindingsverk 198"], 3.6)[0]["id"]
_kz = [float(M._mesh(m)[0][:, 2].mean()) for a in M._stenderverk_for(M.f.by_guid(_kh)) for r in a.IsDecomposedBy for m in r.RelatedObjects if m.Name == "Kubbing"]
assert len(_kz) >= 8 and all(abs(z - (M._mesh(M.f.by_guid(_kh))[0][:, 2].min() + 3.0)) < 0.03 for z in _kz), _kz[:3]
_k3 = M.vegg((0, 40), (6, 40), M.status()["etasjer"][0]["id"], _sty["Yttervegg bindingsverk 198"], 3.0)[0]["id"]
assert not any(m.Name == "Kubbing" for a in M._stenderverk_for(M.f.by_guid(_k3)) for r in a.IsDecomposedBy for m in r.RelatedObjects)
print("Kubbing ok")
# raftekubbing mellom sperrene over vegglinja (takfoten minus utstikket)
_rt = M.lag_med_type(lambda: M.tak([(3000, 0), (3010, 0), (3010, 8), (3000, 8)], M.status()["etasjer"][0]["id"], "saltak", 38, 0.35), "tak", "Saltak, takstein, sperretak 223")[0]["id"]
_rk = [M._mesh(m)[0] for a in M._sperrer_for(_rt) for r in a.IsDecomposedBy for m in r.RelatedObjects if m.Name == "Raftekubbing"]
assert len(_rk) >= 30 and sorted({round(float(V[:, 1].mean()), 1) for V in _rk}) == [0.0, 8.0] or len({round(float(V[:, 1].mean()), 2) for V in _rk}) == 2, len(_rk)
print("Raftekubbing ok")
# hanebjelker (valgfritt) mellom motstående sperrer i saltak: én per sperrepar
_ht = M.lag_med_type(lambda: M.tak([(3100, 0), (3110, 0), (3110, 8), (3100, 8)], M.status()["etasjer"][0]["id"], "saltak", 38, 0.35), "tak", "Saltak, takstein, sperretak 223")[0]["id"]
M.sperrer(_ht, None, True)
_hn = sum(1 for a in M._sperrer_for(_ht) for r in a.IsDecomposedBy for m in r.RelatedObjects if m.Name == "Hanebjelke")
assert _hn * 2 == M.sperre_data(M.f.by_guid(_ht))["sperrer"], _hn
M.sperrer(_ht, None, False)
assert not any(m.Name == "Hanebjelke" for a in M._sperrer_for(_ht) for r in a.IsDecomposedBy for m in r.RelatedObjects)
print("Hanebjelker ok")
# egne priser per dimensjon i kapplista (kr/lm × brutto lm), med sum og i Excel-arket
_kp = M.kappliste()
_dm = _kp["bestilling"][0]["dimensjon"]
M.sett_pris(_dm, 25.5)
_kp2 = M.kappliste()
_b2 = next(b for b in _kp2["bestilling"] if b["dimensjon"] == _dm)
assert abs(_b2["pris"] - 25.5 * _b2["brutto"]) < 0.05 and abs(_kp2["pris"] - _b2["pris"]) < 0.05, (_b2, _kp2["pris"])
assert any("Sum kr" in a["kolonner"] for a in __import__("kappliste").kappliste_ark(_kp2))
M.sett_pris(_dm, None)
assert M.kappliste()["pris"] is None
print("Priser ok")
# trevirket i takopplett (saltak, pulttak, flatt) går ikke inn i hovedtaket
for _tp in ("saltak", "pulttak", "flatt"):
    M.ny()
    _te = M.status()["etasjer"][0]["id"]
    _tt = M.lag_med_type(lambda: M.tak([(0, 0), (10, 0), (10, 8), (0, 8)], _te, "saltak", 38, 0.35), "tak", "Saltak, takstein, sperretak 223")[0]["id"]
    _to = M.takopplett((5, 1.0), _tt, fronthoyde=1.4, taktype=_tp)[0]["id"]
    _ti = {x.GlobalId for a in M._opplettsverk_for(_to) for r in a.IsDecomposedBy for x in r.RelatedObjects}
    _td = {x.GlobalId for rel in M._opplett_gruppe(_to).IsGroupedBy for x in rel.RelatedObjects}
    _tk = [k for k in M.kollisjoner("alle", "alle")["kollisjoner"] if (k["a"] in _ti or k["b"] in _ti) and not (k["a"] in _ti | _td and k["b"] in _ti | _td)]
    assert not _tk, (_tp, [(M.f.by_guid(k["a"]).Name, M.f.by_guid(k["b"]).Name) for k in _tk])
print("Opplettsverk mot hovedtaket ok")
# én elementtegning per element når veggen er delt; c/c fra hvert element, så plateskjøtene treffer stendere
M.ny()
_sty = {t["navn"]: t["id"] for t in M.status()["typer"]}
_ew2 = M.vegg((0, 0), (14, 0), M.status()["etasjer"][0]["id"], _sty["Yttervegg bindingsverk 198"])[0]["id"]
M.aapning(_ew2, 5.4, 1.2, 1.2, 0.9, "vindu")
M.sett_rammeverk(maks_element=6)
_es = M.elementtegninger()["sider"]
assert [x["nr"] for x in _es] == ["V1-1", "V1-2", "V1-3"], [x["nr"] for x in _es]
assert all(M.elementtegning(_ew2, x["nr"], i)["skjoterUtenStender"] == 0 for i, x in enumerate(_es))
assert "fra elementkanten" in _es[1]["svg"]
print("Elementtegning per element ok")
assert len(M.elementtegninger_vegg(_ew2)["sider"]) == 3
print("Elementtegninger for én vegg ok")
_pk = M.kappliste()["perKilde"]
assert _pk and abs(sum(k["lm"] for k in _pk) - sum(r["lm"] for r in M.kappliste()["rader"])) < 0.1
print("Per bygningsdel ok")
# bjelke over en vegg under dekket som går parallelt med bjelkene (spikerslag for himlingen)
M.ny()
_sty = {t["navn"]: t["id"] for t in M.status()["typer"]}
_es = M.status()["etasjer"]
_du = M.dekke([(0, 0), (8, 0), (8, 4), (0, 4)], _es[1]["id"], _sty["Trebjelkelag 250"])[0]["id"]
_bu = lambda: sorted(round(float(M._mesh(m)[0][:, 0].mean()), 3) for a in M._bjelkelag_for(_du) for r in a.IsDecomposedBy for m in r.RelatedObjects if m.Name == "Bjelke")
_u0 = len(_bu())
M.vegg((3.3, 0.2), (3.3, 3.8), _es[0]["id"], _sty["Innervegg 98"])
assert len(_bu()) == _u0 + 1 and any(abs(x - 3.239) < 0.01 for x in _bu()), _bu()
print("Bjelke over vegg under ok")
# eget elementnummer på veggen
M.ny()
_sty = {t["navn"]: t["id"] for t in M.status()["typer"]}
_n1 = M.vegg((0, 0), (6, 0), M.status()["etasjer"][0]["id"], _sty["Yttervegg bindingsverk 198"])[0]["id"]
_n2 = M.vegg((0, 5), (6, 5), M.status()["etasjer"][0]["id"], _sty["Yttervegg bindingsverk 198"])[0]["id"]
M.sett_elementnummer(_n1, "A7")
assert M.elementnummer()[_n1] == "A7" and M.elementnummer()[_n2] == "V2"
try:
    M.sett_elementnummer(_n2, "A7")
    raise AssertionError("dobbelt nummer skal avvises")
except ValueError:
    pass
assert [x["nr"] for x in M.elementtegninger()["sider"]] == ["V2", "A7"]
M.sett_elementnummer(_n1, "")
assert M.elementnummer()[_n1] == "V1"
print("Eget elementnummer ok")
# ytelse: elementliste/kappliste skal ikke vokse kvadratisk med antall vegger
import time as _time
M.ny()
_sty = {t["navn"]: t["id"] for t in M.status()["typer"]}
for _i in range(40):
    M.vegg((_i * 10, 0), (_i * 10 + 8, 0), M.status()["etasjer"][0]["id"], _sty["Yttervegg bindingsverk 198"])
_t0 = _time.time()
M.elementliste()
M.kappliste()
assert _time.time() - _t0 < 5, _time.time() - _t0
print("Ytelse lister ok")

import ifcopenshell.geom  # noqa: E402
# rask boksgeometri for trevirket skal gi samme hjørner som geometrikjernen, med normaler utover
_s = M._visning_innstillinger()
_ant = 0
for _m in M.f.by_type("IfcMember")[:300]:
    _rb = M._rask_boks(_m)
    if _rb is None:
        continue
    _vo = np.asarray(ifcopenshell.geom.create_shape(_s, _m).geometry.verts).reshape(-1, 3)
    _a = np.sort(np.unique(np.round(_vo, 3), axis=0), axis=0)
    _b = np.sort(np.unique(np.round(_rb[0].reshape(-1, 3), 3), axis=0), axis=0)
    assert _a.shape == _b.shape and np.abs(_a - _b).max() < 2e-3, _m.Name
    _v, _f = _rb[0].reshape(-1, 3), _rb[1].reshape(-1, 3)
    assert np.einsum("ij,ij->i", _v[_f[:, 0]], np.cross(_v[_f[:, 1]], _v[_f[:, 2]])).sum() > 0
    _ant += 1
assert _ant > 50, _ant
print("Rask boksgeometri ok")

# vegg kappet mot taket: høyde, areal og vekt fra den virkelige formen (ikke ekstruderingen før kappingen)
M.ny()
_st = M.status(); _e = _st["etasjer"][0]["id"]; _ty = {x["navn"]: x["id"] for x in _st["typer"]}
_kw = [M.vegg(a, b, _e, _ty["Yttervegg bindingsverk 198"])[0]["id"] for a, b in [((0, 0), (14, 0)), ((14, 0), (14, 8)), ((14, 8), (0, 8)), ((0, 8), (0, 0))]]
M.lag_med_type(lambda: M.tak([(0, 0), (14, 0), (14, 8), (0, 8)], _e, "saltak", 30, 0.33), "tak", "Saltak, takstein, sperretak 223")
_mq = M.mengde(M.f.by_guid(_kw[0]))[0]
assert 2.6 < _mq["hoyde"] < 2.9 and 35 < _mq["arealNetto"] < 40, _mq
_mg = M.mengde(M.f.by_guid(_kw[1]))[0]
assert 4.5 < _mg["hoyde"] < 5.2 and 27 < _mg["arealNetto"] < 32, _mg
_el = {x["nr"]: x for x in M.elementliste()}
assert _el["V1"]["hoyde"] < 2.9 and _el["V2"]["hoyde"] > 4.5, _el
M.aapning(_kw[1], 3, 1.0, 1.0, 3.0, "vindu")
_mg2 = M.mengde(M.f.by_guid(_kw[1]))[0]
assert abs(_mg2["arealNetto"] - (_mg["arealNetto"] - 1.0)) < 0.05 and abs(_mg2["arealBrutto"] - _mg["arealNetto"]) < 0.05, _mg2
print("Kappet vegg mengder ok")

# ikke-bærende innervegg: ingen overligger eller dobbeltstendere over døren, bare losholt mellom karmstenderne
_iw = M.vegg((0, 20), (5, 20), _e, _ty["Innervegg 98"], None, "midt")[0]["id"]
M.aapning(_iw, 2, 0.9, 2.1, 0, "dor")
_in = [m.Name for a in M._stenderverk_for(M.f.by_guid(_iw)) for r in a.IsDecomposedBy for m in r.RelatedObjects]
assert "Overligger" not in _in and "Dobbeltstender" not in _in and _in.count("Losholt") == 1 and _in.count("Karmstender") == 2, _in
_yn = [m.Name for a in M._stenderverk_for(M.f.by_guid(_kw[0])) for r in a.IsDecomposedBy for m in r.RelatedObjects]
M.aapning(_kw[0], 3, 1.2, 1.2, 0.9, "vindu")
_yn = [m.Name for a in M._stenderverk_for(M.f.by_guid(_kw[0])) for r in a.IsDecomposedBy for m in r.RelatedObjects]
assert "Overligger" in _yn and "Dobbeltstender" in _yn, "yttervegg (bærende) beholder overligger"
print("Ikke-bærende vegg uten overligger ok")
_bw = M.buet_vegg((0, 30), (3, 31.5), (6, 30), _e, _ty["Innervegg 98"], None, "midt")[0]["id"]
M.aapning(_bw, 2.5, 0.9, 2.1, 0, "dor")
_bn = [m.Name for a in M._stenderverk_for(M.f.by_guid(_bw)) for r in a.IsDecomposedBy for m in r.RelatedObjects]
assert "Overligger" not in _bn and "Dobbeltstender" not in _bn and "Losholt" in _bn and _bn.count("Karmstender") == 2, _bn
print("Ikke-bærende buet vegg ok")

# vindu høyt oppe i gavlveggen: overliggeren skal over vinduet (begrenset av toppsvillen der vinduet står, ikke ved takfoten)
M.aapning(_kw[3], 4.0, 0.8, 0.8, 3.0, "vindu")
_gd = [m for a in M._stenderverk_for(M.f.by_guid(_kw[3])) for r in a.IsDecomposedBy for m in r.RelatedObjects]
_ov = [M._mesh(m)[0] for m in _gd if m.Name == "Overligger"]
assert _ov and float(_ov[0][:, 2].min()) >= 3.8, [float(v_[:, 2].min()) for v_ in _ov]
_lo = [M._mesh(m)[0] for m in _gd if m.Name == "Losholt"]
assert _lo and float(_lo[0][:, 2].max()) <= 3.0, "losholt under vinduet"
assert not any(f["id"] == "aapning-over-topp" for f in M.regelkontroll()["funn"]), "vinduet i gavlen får plass"
M.aapning(_kw[1], 1.5, 1.0, 1.0, 3.2, "vindu")
assert any(f["id"] == "aapning-over-topp" for f in M.regelkontroll()["funn"]), "vindu over veggtoppen skal varsles"
print("Vindu i gavl ok")

# bjelker lengre enn største handelslengde skjøtes over bærende vegg under; kubbing regnes per spenn mellom opplegg
M.ny()
_st = M.status(); _e = _st["etasjer"][0]["id"]; _e2 = _st["etasjer"][1]["id"]; _ty = {x["navn"]: x["id"] for x in _st["typer"]}
for a, b in [((0, 0), (14, 0)), ((14, 0), (14, 8)), ((14, 8), (0, 8)), ((0, 8), (0, 0))]:
    M.vegg(a, b, _e, _ty["Yttervegg bindingsverk 198"])
_sd = M.dekke([(0, 0), (14, 0), (14, 8), (0, 8)], _e2, _ty["Trebjelkelag 250"])[0]["id"]
_s0 = M.bjelkelag_data(M.f.by_guid(_sd))
M.vegg((0.2, 4), (13.8, 4), _e, _ty["Yttervegg bindingsverk 198"])
_sd = M.f.by_type("IfcSlab")[0].GlobalId
_s1 = M.bjelkelag_data(M.f.by_guid(_sd))
assert _s1["bjelker"] == 2 * _s0["bjelker"] and _s1["kubbinger"] < _s0["kubbinger"], (_s0, _s1)
_bl = [float(M.mengde(m)[0].get("lengde") or 0) for a in M._bjelkelag_for(_sd) for r in a.IsDecomposedBy for m in r.RelatedObjects if m.Name == "Bjelke"]
assert max(_bl) <= 5.7, max(_bl)
print("Bjelkeskjøt over bærevegg ok")

# lange sviller, lekter og mønebord skjøtes i handelslengder (sviller over stender, lekter over sløyfe), forskjøvet
M.ny()
_st = M.status(); _e = _st["etasjer"][0]["id"]; _ty = {x["navn"]: x["id"] for x in _st["typer"]}
_lw = [M.vegg(a, b, _e, _ty["Yttervegg bindingsverk 198"])[0]["id"] for a, b in [((0, 0), (14, 0)), ((14, 0), (14, 8)), ((14, 8), (0, 8)), ((0, 8), (0, 0))]]
M.lag_med_type(lambda: M.tak([(0, 0), (14, 0), (14, 8), (0, 8)], _e, "saltak", 30, 0.33), "tak", "Saltak, takstein, sperretak 223")
assert all(b["skjotes"] == 0 for b in M.kappliste()["bestilling"]), [(b["dimensjon"], b["skjotes"]) for b in M.kappliste()["bestilling"]]
_sv = [m for a in M._stenderverk_for(M.f.by_guid(_lw[0])) for r in a.IsDecomposedBy for m in r.RelatedObjects if "svill" in m.Name]
_bj = sorted(round(float(M._mesh(m)[0][:, 0].max()), 2) for m in _sv if m.Name == "Bunnsvill")[:-1]
_tj = sorted(round(float(M._mesh(m)[0][:, 0].max()), 2) for m in _sv if m.Name == "Toppsvill")[:-1]
assert _bj and _tj and not set(_bj) & set(_tj), (_bj, _tj)
_iw2 = M.vegg((0, 30), (14, 30), _e, _ty["Yttervegg bindingsverk 198 + 48 installasjon"])[0]["id"]
_il = [float(M.mengde(m)[0].get("lengde") or 0) for a in M._stenderverk_for(M.f.by_guid(_iw2)) for r in a.IsDecomposedBy for m in r.RelatedObjects if m.Name == "Installasjonslekt"]
assert _il and max(_il) <= 5.7, max(_il)
assert any(r["del"] == "Sperre" and r["vinkel"] == 30.0 for r in M.kappliste()["rader"]), "kappvinkel for sperrer"
assert all(r["vinkel"] is None for r in M.kappliste()["rader"] if r["del"] == "Bunnsvill")
assert any(r["del"] == "Stender" and r["vinkel"] == 30.0 for r in M.kappliste()["rader"]), "stendere i gavlen får skrått kapp"
print("Skjøting i handelslengder ok")

# råhull for dører og vinduer: karm + 10 mm på sidene og over (og under vinduer), med veggelement
M.aapning(_lw[0], 2, 1.2, 1.2, 0.9, "vindu")
M.aapning(_lw[0], 6, 0.9, 2.1, 0, "dor")
_rh = {r["art"]: r for r in M.raahull()}
assert set(_rh) == {"Dør", "Vindu"} and abs(_rh["Dør"]["raaH"] - 2.11) < 1e-3 and abs(_rh["Vindu"]["raaH"] - 1.22) < 1e-3, _rh
assert _rh and all(abs(r["raaB"] - r["karmB"] - 0.02) < 1e-3 for r in _rh.values()), _rh
assert any(r["element"] for r in _rh.values())
assert any(a["navn"] == "Råhull" for a in __import__("kappliste").kappliste_ark(M.kappliste()))
print("Råhull ok")

# sidekapp for sperrer som møter graten i valmtak (45° i plan for vanlig valm)
M.lag_med_type(lambda: M.tak([(0, 60), (10, 60), (10, 68), (0, 68)], _e, "valm", 30, 0.33), "tak", "Saltak, takstein, sperretak 223")
assert any(r["del"] == "Sperre" and r["vinkel"] == "30/45" for r in M.kappliste()["rader"]), [r["vinkel"] for r in M.kappliste()["rader"] if r["del"] == "Sperre"]
print("Sidekapp ok")

# IFC fra et annet program (IFC2X3, meter, vegg som trekantnett, dobbel GUID): konverteres til rent IFC4 med
# redigerbare vegger, dekke, dør og vindu; stenderverk og mengder virker
import fremmed_testdata as _ft  # noqa: E402
_fs = _ft.lag(os.path.join(tempfile.mkdtemp(), "fremmed.ifc"), "IFC2X3")
_an = M.ifc_analyse(_fs)
assert _an["schema"] == "IFC2X3" and _an["dobleGuid"] == 1 and _an["klasser"].get("IfcWall") == 4, _an
_kr = M.konverter_ifc(_fs)
assert M.f.schema == "IFC4" and _kr["vegger"] == 4 and _kr["dekker"] == 1 and _kr["dorer"] == 1 and _kr["vinduer"] == 1, _kr
_kv = [M.mengde(w)[0] for w in M.f.by_type("IfcWall")]
assert sorted(round(q["lengde"], 2) for q in _kv) == [7.0, 7.0, 10.0, 10.0] and all(abs(q["hoyde"] - 2.7) < 0.01 for q in _kv), _kv
assert all(M._stenderverk_for(w) for w in M.f.by_type("IfcWall")), "importerte vegger med bindingsverk får stenderverk"
assert len({e.GlobalId for e in M.f.by_type("IfcRoot")}) == len(M.f.by_type("IfcRoot")), "unike GUID-er"
import ifcopenshell.validate as _iv  # noqa: E402
_lg = _iv.json_logger()
_iv.validate(M.f, _lg)
assert not _lg.statements, _lg.statements[:3]
print("Konvertering av IFC fra annet program ok")

# plantegning (DXF) til vegger: linjepar blir vegger, hjørner kobles, gap med slagbue blir dør, glasslinje ikke vegg
import plan_testdata as _pt  # noqa: E402
M.ny()
_pr = M.plan_til_vegger(_pt.lag(os.path.join(tempfile.mkdtemp(), "plan.dxf")), M.status()["etasjer"][0]["id"])
assert _pr["vegger"] == 5 and _pr["dorer"] == 1 and _pr["vinduer"] == 1, _pr
_pl = sorted(round(M._vegg_akse(w)[2], 2) for w in M.f.by_type("IfcWall"))
assert _pl == [6.75, 6.75, 6.75, 9.75, 9.75], _pl
print("Vegger fra plantegning ok")

# IFC-sjekk: funn deles i automatisk og manuelt; automatiske fikses (GUID, etasje, navn, tomme relasjoner, åpning uten
# vegg, proxy til riktig klasse, mengder, merker)
import ifcopenshell.api as _A  # noqa: E402
_sj = _ft.lag(os.path.join(tempfile.mkdtemp(), "sjekk.ifc"), "IFC4")
_sf = ifcopenshell.open(_sj)
_stx = _sf.by_type("IfcBuildingStorey")[0]
_A.run("spatial.assign_container", _sf, relating_structure=_stx, products=[_A.run("root.create_entity", _sf, ifc_class="IfcBuildingElementProxy", name="Interior Wall 98")])
_A.run("root.create_entity", _sf, ifc_class="IfcOpeningElement")
_sf.write(_sj)
M.aapne(_sj)
_r1 = M.ifc_sjekk()
_a1 = {x["id"] for x in _r1["auto"]}
assert {"guid", "etasje", "aapninger", "proxy", "mengder", "merker"} <= _a1 and any(x["id"] == "form" for x in _r1["manuelt"]), (_a1, _r1["manuelt"])
M.ifc_fiks(list(_a1))
_a2 = {x["id"] for x in M.ifc_sjekk()["auto"]}
assert not ({"guid", "etasje", "aapninger", "proxy", "merker"} & _a2), _a2
assert any(e.Name == "Interior Wall 98" for e in M.f.by_type("IfcWall"))
print("IFC-sjekk ok")

# spennkontroll: egen beregning (C24) gir forslag; «bruk» bytter dimensjon (ny typevariant) og bygger bjelkelaget på nytt
M.ny()
_st = M.status(); _e = _st["etasjer"][0]["id"]; _ty = {x["navn"]: x["id"] for x in _st["typer"]}
for a, b in [((0, 0), (8, 0)), ((8, 0), (8, 4.6)), ((8, 4.6), (0, 4.6)), ((0, 4.6), (0, 0))]:
    M.vegg(a, b, _e, _ty["Yttervegg bindingsverk 198"])
_sd = M.dekke([(0, 0), (8, 0), (8, 4.6), (0, 4.6)], _st["etasjer"][1]["id"], _ty["Trebjelkelag 250"])[0]["id"]
_sk = M.spennkontroll_bjelkelag(M.f.by_guid(_sd))
assert not _sk["ok"] and _sk["forslag"], _sk
_tb = {r["dimensjon"]: r["spenn"] for r in M.spenntabell("dekke")["rader"]}
assert _tb["48×148"] < _tb["48×223"] < _tb["48×298"], _tb
_sk2 = M.bruk_dimensjon(_sd, _sk["forslag"][0]["dimensjon"])["kontroll"]
assert _sk2["ok"] and M.bjelkelag_data(M.f.by_guid(_sd))["dimensjon"] == _sk["forslag"][0]["dimensjon"], (_sk2, M.bjelkelag_data(M.f.by_guid(_sd)))
assert not any(f["id"] == "bjelke-spenn" for f in M.regelkontroll()["funn"])
M.sett_laster(nyttelast=4.0)
assert any(f["id"] == "bjelke-spenn" for f in M.regelkontroll()["funn"]), "høyere nyttelast gjør spennet for langt"
print("Spennkontroll ok")

# klaring mellom karm og råhull: per vindu og prosjektets standard; stenderverk og råhullsliste følger
M.ny()
_st = M.status(); _e = _st["etasjer"][0]["id"]; _ty = {x["navn"]: x["id"] for x in _st["typer"]}
_kw = M.vegg((0, 0), (6, 0), _e, _ty["Yttervegg bindingsverk 198"])[0]["id"]
M.aapning(_kw, 3, 1.2, 1.2, 0.9, "vindu")
_kwin = M.f.by_type("IfcWindow")[0].GlobalId
assert abs(M.raahull()[0]["raaB"] - 1.22) < 1e-3
M.sett_klaring([_kwin], 0.015, 0.02, 0.005)
_rk = M.raahull()[0]
assert abs(_rk["raaB"] - 1.23) < 1e-3 and abs(_rk["raaH"] - 1.225) < 1e-3, _rk
_ds = sorted(float(M._mesh(m)[0][:, 0].min()) for a in M._stenderverk_for(M.f.by_guid(_kw)) for r in a.IsDecomposedBy for m in r.RelatedObjects if m.Name == "Dobbeltstender")
assert abs(_ds[0] - (2.4 - 0.015 - 0.048)) < 2e-3, _ds
M.sett_klaring([_kwin], fjern=True)
M.sett_klaring(None, 0.012)
assert abs(M.raahull()[0]["raaB"] - 1.224) < 1e-3, M.raahull()[0]
print("Klaring rundt karm ok")

# import av trekantnett fra andre programmer: STL, PLY, Collada (med enhet og nodeflytting) og 3DS
import nett_testdata as _nt  # noqa: E402
import importer as _im  # noqa: E402
_nd = _nt.lag(tempfile.mkdtemp())
for _x in ("stl", "ply", "dae", "3ds"):
    _V, _F = _im.les_nett(os.path.join(_nd, "k." + _x))
    assert len(_V) == 8 and len(_F) == 12, (_x, _V.shape, _F.shape)
_V, _F = _im.les_nett(os.path.join(_nd, "k.dae"))
assert abs(float(_V[:, 0].min()) - 1.0) < 1e-6 and abs(float(_V.max(axis=0)[1]) - 0.01) < 1e-6, (_V.min(axis=0), _V.max(axis=0))
assert M.importer_forhandsvis(os.path.join(_nd, "k.stl"))["trekanter"] == 12
print("Import STL, PLY, Collada og 3DS ok")

# tittelfelt: nye maler er gyldige, og etikettene følger tegningsspråket
import tittelfelt as _tfm  # noqa: E402
for _m in _tfm.INNEBYGDE:
    M._sjekk_mal(_m)
assert len(_tfm.INNEBYGDE) >= 6
M.sett_tegningssprak("en")
assert "Drawing no." in M.svg_tittelfelt(_tfm.STANDARD, {"nummer": "A-101"}, 200, 100)[0]
M.sett_tegningssprak("nb")
assert "Tegningsnr." in M.svg_tittelfelt(_tfm.STANDARD, {"nummer": "A-101"}, 200, 100)[0]
print("Tittelfelt ok")

# spennkontroll for enkeltbjelke: lastbredde gir forslag til høyere limtrebjelke, og forslaget endrer tverrsnittet
_bj = M.bjelke((0, 40), (6, 40), _e, 0.115, 0.36)[0]["id"]
_k = M.bjelkekontroll(M.f.by_guid(_bj))
assert _k["stottes"] and _k["materiale"] == "GL30c" and _k["ok"] and _k["dimensjon"] == "115×360", _k
_k = M.sett_bjelkelast(_bj, lastbredde=3.0)["kontroll"]
assert not _k["ok"] and _k["forslag"] and _k["forslag"][0]["dimensjon"].startswith("115×"), _k
_k2 = M.bruk_bjelkedimensjon(_bj, _k["forslag"][0]["dimensjon"])["kontroll"]
assert _k2["ok"] and _k2["dimensjon"] == _k["forslag"][0]["dimensjon"], _k2
_v = M._mesh(M.f.by_guid(_bj))[0]
assert abs(float(_v[:, 2].max() - _v[:, 2].min()) - float(_k2["dimensjon"].split("×")[1]) / 1000) < 1e-3
_kt = M.sett_bjelkelast(_bj, lastart="tak", vinkel=35)["kontroll"]
assert _kt["lastart"] == "tak" and _kt["maks"] != _k2["maks"]
# stål: profil fra målene, forslag til større profil i samme serie, og profilet endrer tverrsnittet
_sb = M.bjelke((0, 42), (6, 42), _e, 0.15, 0.30, None, "stål")[0]["id"]
_k = M.bjelkekontroll(M.f.by_guid(_sb))
assert _k["materiale"] == "S355" and _k["dimensjon"] == "IPE 300" and _k["ok"], _k
_k = M.sett_bjelkelast(_sb, lastbredde=9.0)["kontroll"]
assert not _k["ok"] and _k["forslag"][0]["dimensjon"].startswith("IPE "), _k
_k = M.bruk_bjelkedimensjon(_sb, "HEB 300")["kontroll"]
assert _k["dimensjon"] == "HEB 300" and _k["ok"], _k
_v = M._mesh(M.f.by_guid(_sb))[0]
assert abs(float(_v[:, 2].max() - _v[:, 2].min()) - 0.30) < 1e-3
# betong: nødvendig armering og forslag til høyere bjelke når spennet er for langt
_cb = M.bjelke((0, 44), (6, 44), _e, 0.25, 0.4, None, "betong")[0]["id"]
_k = M.sett_bjelkelast(_cb, lastbredde=4.0)["kontroll"]
assert _k["materiale"] == "B30" and _k["ok"] and 540 < _k["armering"] < 580 and _k["jern"], _k
_k = M.sett_bjelkelast(_cb, lastbredde=12.0)["kontroll"]
assert not _k["ok"] and _k["forslag"] and int(_k["forslag"][0]["dimensjon"].split("×")[1]) > 400, _k
print("Bjelkekontroll ok")

# landskap (LARK): kantstein, støttemur og gjerde følger terrenget; masseberegning og beplantningsliste
from viddearch_engine import Modell as _ML  # noqa: E402
_L = _ML()
_L.ny()
_le = _L.etasjer()[0]["id"]
_L.terreng([(-20, -20), (40, -20), (40, 40), (-20, 40)], [(-20, -20, 0), (40, -20, 0), (40, 40, 3), (-20, 40, 3), (10, 10, 1.5)])
_kid = _L.kantstein([(0, 0), (10, 0), (10, 5)], _le)[0]["id"]
_kv = _L._mesh(_L.f.by_guid(_kid))[0]
assert abs(float(_kv[:, 2].max()) - (_L.terrenghoyde(10, 5) + 0.10)) < 0.05, "kantsteinen står 100 mm over terrenget"
_mid = _L.stottemur([(0, 20), (15, 20)], _le, "betong", 1.2)[0]["id"]
_mv = _L._mesh(_L.f.by_guid(_mid))[0]
assert abs(float(_mv[:, 2].max()) - (max(_L.terrenghoyde(0, 20), _L.terrenghoyde(15, 20)) + 1.2)) < 0.05
assert abs(float(_mv[:, 2].min()) - (min(_L.terrenghoyde(0, 20), _L.terrenghoyde(15, 20)) - 0.4)) < 0.05, "fundament under terrenget"
_L.stottemur([(0, 25), (15, 25)], _le, "naturstein", None, None, 3.0)
for _ga in ("staket", "plank", "netting", "spiler"):
    _L.gjerde([(0, -5), (12, -5), (12, 0)], _le, _ga, 1.2)
_L.terrengflate([(20, 0), (30, 0), (30, 10), (20, 10)], _le, "heller", 1.0)
_L.vegetasjon((3, 3), _le, "bjork")
_L.vegetasjon((6, 3), _le, "hekk", lengde=5)
_mb = _L.masseberegning()
assert _mb["rader"] and _mb["skjaering"] > 10 and _mb["fylling"] == 0, _mb
_ll = _L.landskapsliste()
assert any(r["art"] == "bjork" and r["antall"] == 1 for r in _ll["planter"]) and any(r["art"] == "hekk" and r["lengde"] == 5 for r in _ll["planter"])
assert any(r["type"] == "STOTTEMUR" and r["areal"] > 15 for r in _ll["linjer"]) and sum(1 for r in _ll["linjer"] if r["type"] == "GJERDE") == 4
try:
    _L.stottemur([(0, 30), (5, 30)], _le, "betong", None, None, -5.0)
    raise AssertionError("toppkote under terrenget skal avvises")
except ValueError:
    pass
print("Landskap ok")

# uteoppholdsareal: valgte typer, minus smale og bratte deler; krav per boenhet
_M2 = _ML()
_M2.ny()
_me = _M2.etasjer()[0]["id"]
_M2.terreng([(-20, -20), (60, -20), (60, 40), (-20, 40)], [(-20, -20, 0), (60, -20, 0), (60, 40, 0), (-20, 40, 0), (45, 10, 0), (50, 10, 3), (55, 10, 3)])
_M2.terrengflate([(0, 0), (20, 0), (20, 15), (0, 15)], _me, "gress")
_M2.terrengflate([(0, 20), (30, 20), (30, 24), (0, 24)], _me, "gress")
_M2.terrengflate([(25, 0), (35, 0), (35, 10), (25, 10)], _me, "asfalt")
_M2.terrengflate([(44, 0), (56, 0), (56, 20), (44, 20)], _me, "gress")
_mu = _M2.mua()
_g = {round(r["areal"]): r for r in _mu["rader"]}
assert _g[300]["mua"] == 300 and _g[120]["mua"] == 0 and _g[120]["grunn"] == "smal" and _g[100]["grunn"] == "type", _mu
assert 0 < _g[240]["mua"] < 240 and "bratt" in _g[240]["grunn"], _mu
_mu2 = _M2.sett_mua_kriterier(kravPerEnhet=100, enheter=5)
assert _mu2["krav"] == 500 and _mu2["oppfylt"] is False
_mu3 = _M2.sett_mua_kriterier(minBredde=3)
assert _mu3["sum"] > _mu["sum"]
print("Uteoppholdsareal ok")

# fallanalyse: fall bort fra bygget langs fasadene, fallpiler og lavpunkter i situasjonsplanen
_F = _ML()
_F.ny()
_fe = _F.etasjer()[0]["id"]
_fty = {t["navn"]: t["id"] for t in _F.status()["typer"]}
for _a, _b in [((0, 0), (10, 0)), ((10, 0), (10, 8)), ((10, 8), (0, 8)), ((0, 8), (0, 0))]:
    _F.vegg(_a, _b, _fe, _fty["Yttervegg bindingsverk 198"])
_F.terreng([(-20, -20), (30, -20), (30, 30), (-20, 30)], [(-20, -20, 1.0), (30, -20, -1.5), (30, 30, -1.5), (-20, 30, 1.0)])
_fa = _F.fallanalyse()
assert [f for f in _fa["fasader"] if f["p"][0] < -0.1] and all(not f["ok"] for f in _fa["fasader"] if f["p"][0] < -0.1), "vestsiden heller mot bygget"
assert all(f["ok"] for f in _fa["fasader"] if f["p"][0] > 10.1), "østsiden heller bort"
_F.terrengflate([(-15, -15), (25, -15), (25, -3), (-15, -3)], _fe, "gress")
assert _F.fallanalyse()["piler"], "fallpiler på terrengflaten"
assert any(p.get("farge") == "#dc2626" for p in _F._terrengfall_plan())
assert not any(p.get("fall") for p in _F.tegn_plan(_fe)["prim"]), "fall vises bare i situasjonsplanen"
print("Fallanalyse ok")

# armering: bjelke (lengdejern fra spennkontrollen og bøyler), dekke og vegg med nett; bøyeliste og IFC
_A = _ML()
_A.ny()
_ae = _A.etasjer()[0]["id"]
_aty = {t["navn"]: t["id"] for t in _A.status()["typer"]}
_ab = _A.bjelke((0, 0), (6, 0), _ae, 0.25, 0.4, None, "betong")[0]["id"]
_A.sett_bjelkelast(_ab, lastbredde=4)
_ar = _A.armer(_ab)[0]
_g = {(r["diameter"], r["form"]): r for r in _ar["liste"]["rader"]}
assert _g[(12, "rett")]["antall"] == 5 and _g[(10, "rett")]["antall"] == 2 and _g[(8, "bøyle")]["antall"] == 30, _ar
_lj = [b for b in _A.f.by_type("IfcReinforcingBar") if b.Name == "Lengdejern"]
_zmin = min(float(_A._mesh(b)[0][:, 2].min()) for b in _lj)
assert abs(_zmin - (2.6 + 0.035 + 0.008)) < 0.002, _zmin
_ad = _A.dekke([(0, 0), (5, 0), (5, 4), (0, 4)], _ae, _aty["Dekke betong 250"])[0]["id"]
assert _A.armer(_ad, topp=True)[0]["stenger"] == 90
_aw = _A.vegg((0, 6), (4, 6), _ae, _aty["Betongvegg 200"])[0]["id"]
assert _A.armer(_aw)[0]["stenger"] == 70
assert _A.boyeliste()["vekt"] > 400
_A.fjern_armering(_ab)
assert not _A._armering_for(_ab)
try:
    _A.armer(_A.bjelke((0, 9), (3, 9), _ae, 0.1, 0.2, None, "tre")[0]["id"])
    raise AssertionError("tre skal ikke armeres")
except ValueError:
    pass
print("Armering ok")

# byggegrop: terrenget graves ut under bygget med arbeidsrom og skråning, volumet følger masseberegningen
_G = _ML()
_G.ny()
_ge = _G.etasjer()[0]["id"]
_gt = {x["navn"]: x["id"] for x in _G.status()["typer"]}
for _a, _b in [((0, 0), (10, 0)), ((10, 0), (10, 8)), ((10, 8), (0, 8)), ((0, 8), (0, 0))]:
    _G.vegg(_a, _b, _ge, _gt["Yttervegg bindingsverk 198"])
try:
    _G.byggegrop(None, -2.0)
    raise AssertionError("byggegrop uten terreng skal feile")
except ValueError:
    pass
_G.terreng([(-20, -20), (30, -20), (30, 30), (-20, 30)], [(-20, -20, 0), (30, -20, 0), (30, 30, 0), (-20, 30, 0)])
_gr = _G.byggegrop(None, -2.0, 0.5, 1.0)[0]
_gf = 2 / 3 * (99 + 195 + (99 * 195) ** 0.5)
assert abs(_gr["volum"] - _gf) / _gf < 0.03, _gr
assert abs(_G.terrenghoyde(5, 4) + 2) < 0.01 and abs(_G.terrenghoyde(11.5, 4) + 1) < 0.1 and abs(_G.terrenghoyde(14, 4)) < 0.05
assert any(r["art"] == "byggegrop" for r in _G.masseberegning()["rader"])
_G.fjern_byggegrop()
assert _G.byggegrop_data() is None and abs(_G.terrenghoyde(5, 4)) < 0.01
print("Byggegrop ok")

# male enkeltflater: én side av veggen får eget materiale og farge, følger delen når den roteres, og arealet listes
import base64 as _b64
_F = _ML()
_F.ny()
_fe = _F.etasjer()[0]["id"]
_ft = {x["navn"]: x["id"] for x in _F.status()["typer"]}
_fw = _F.vegg((0, 0), (5, 0), _fe, _ft["Yttervegg bindingsverk 198"])
_fw = (_fw[0] if isinstance(_fw, tuple) else _fw)["id"]
_F.mal_flate(_fw, [0, -1, 0], "Maling grå", "#888888")
_fg = _F.geometri([_fw])["elementer"][0]
_fm = np.frombuffer(_b64.b64decode(_fg["m"]), np.int32)
assert _fg["mat"][-1]["navn"] == "Maling grå" and (_fm == len(_fg["mat"]) - 1).sum() >= 2
assert _F.flatemalingsliste()["sum"] == [{"materiale": "Maling grå", "farge": "#888888", "areal": 15.0}]
_F.roter([_fw], 90, (0, 0))
assert _F.flatemaling_for(_fw)["flater"][0]["verden"] == [1.0, 0.0, 0.0] or _F.flatemaling_for(_fw)["flater"][0]["verden"] == [1.0, -0.0, 0.0]
_F.mal_flate(_fw, [1, 0, 0], "", "")
assert not _F.flatemalingsliste()["rader"]
try:
    _F.mal_flate(_fw, [1, 0, 0], "X", "grå")
    raise AssertionError("ugyldig farge skal feile")
except ValueError:
    pass
print("Flatemaling ok")

# faser: bygges/rives i fase, status i hver fase etter filter, tegnestil i planen og IFC-status i takt
_P = _ML()
_P.ny()
_pe = _P.etasjer()[0]["id"]
_pt = {x["navn"]: x["id"] for x in _P.status()["typer"]}
_pw = []
for _a, _b in [((0, 0), (5, 0)), ((5, 0), (5, 4)), ((5, 4), (0, 4))]:
    _r = _P.vegg(_a, _b, _pe, _pt["Yttervegg bindingsverk 198"])
    _pw.append((_r[0] if isinstance(_r, tuple) else _r)["id"])
assert _P.faser()["faser"] == ["Eksisterende", "Ny"]
_P.sett_faser(["Eksisterende", "Fase 1", "Fase 2"], 2)
_P.sett_fase([_pw[0]], 0)
_P.sett_fase([_pw[1]], 0, 1)
_P.sett_fase([_pw[2]], 1)
assert [_P.status_for(_P.f.by_guid(g)) for g in _pw] == ["EXISTING", "DEMOLISH", "NEW"]
assert [_P.fase_status(1, "vis")["status"].get(g) for g in _pw] == ["EXISTING", "DEMOLISH", "NEW"]
assert [_P.fase_status(1, "ferdig")["status"].get(g) for g in _pw] == ["EXISTING", None, "NEW"]
assert [_P.fase_status(2, "vis")["status"].get(g) for g in _pw] == ["EXISTING", None, "EXISTING"]
assert [_P.fase_status(0, "vis")["status"].get(g) for g in _pw] == ["EXISTING", "EXISTING", None]
_pp = _P.tegn_plan(_pe, 1.2, False, "fase:1:vis")["prim"]
assert any(p.get("stiplet") and p.get("el") == _pw[1] for p in _pp)
assert not any(p.get("el") == _pw[1] for p in _P.tegn_plan(_pe, 1.2, False, "fase:1:ferdig")["prim"])
try:
    _P.sett_fase([_pw[0]], 2, 1)
    raise AssertionError("rives før bygget skal feile")
except ValueError:
    pass
print("Faser ok")

# koordinatsystem: transversal Mercator mot kjente verdier, nullpunkt mot kart begge veier og IfcMapConversion i fila
import georef as _geo
_ge, _gn = _geo.til_tm(60, 9, 9)
assert abs(_ge - 500000) < 1e-6 and abs(_gn - 6651411.19) < 0.05, (_ge, _gn)
_gb, _gl = _geo.fra_tm(*_geo.til_tm(59.9139, 10.7522, 9), 9)
assert abs(_gb - 59.9139) < 1e-7 and abs(_gl - 10.7522) < 1e-7
_ntm = _geo.SYSTEMER["EPSG:5110"]
assert [round(x, 3) for x in _geo.til_tm(58, 10.5, 10.5, 1.0, 1e5, _geo._n0(_ntm))] == [100000.0, 1000000.0]
_G2 = _ML()
_G2.ny()
_G2.sett_prosjektinfo({"breddegrad": 59.9139, "lengdegrad": 10.7522, "kote0": 12.5, "nordvinkel": 0})
_gf = _G2.foreslaa_georeferanse()
assert _gf["epsg"] == "EPSG:25832" and abs(_gf["rotasjon"] - _gf["konvergens"]) < 1e-9 and _gf["konvergens"] > 0
_G2.sett_georeferanse(_gf["epsg"], _gf["ost"], _gf["nord"], _gf["hoyde"], 30)
_gk = _G2.til_kart(10, 0, 1)
_gp = _G2.fra_kart(_gk["ost"], _gk["nord"], _gk["hoyde"])
assert abs(_gp["x"] - 10) < 1e-3 and abs(_gp["y"]) < 1e-3 and abs(_gp["z"] - 1) < 1e-6
assert _G2.f.by_type("IfcMapConversion")[0].TargetCRS.VerticalDatum == "NN2000"
assert any("NN2000" in (p.get("tekst") or "") for p in _G2.georef_prim())
_G2.fjern_georeferanse()
assert not _G2.georeferanse()["satt"]
print("Koordinatsystem ok")

# utsetting: hjørner og aksekryss med kartkoordinater, CSV og egen tegning når prosjektet er georeferert
_U = _ML()
_U.ny()
_ue = _U.etasjer()[0]["id"]
_ut = {x["navn"]: x["id"] for x in _U.status()["typer"]}
for _a, _b in [((0, 0), (10, 0)), ((10, 0), (10, 8)), ((10, 8), (0, 8)), ((0, 8), (0, 0))]:
    _U.vegg(_a, _b, _ue, _ut["Yttervegg bindingsverk 198"])
_U.lagre_akse((5, -2), (5, 10), "2")
_U.lagre_akse((-2, 4), (12, 4), "B")
_ud = _U.utsettingspunkter()
assert not _ud["georeferert"] and any(p["beskrivelse"] == "Akse 2/B" and (p["x"], p["y"]) == (5.0, 4.0) for p in _ud["punkter"])
assert sum(1 for p in _ud["punkter"] if p["beskrivelse"] == "Hjørne yttervegg") == 4
try:
    _U.utsetting_csv()
    raise AssertionError("CSV uten georeferanse skal feile")
except ValueError:
    pass
_U.sett_georeferanse("EPSG:25832", 597000.0, 6643000.0, 10.0, 0)
_uc = _U.utsetting_csv()["csv"].splitlines()
assert _uc[0] == "Punkt;N;Ø;H;Beskrivelse" and len(_uc) == len(_ud["punkter"]) + 1
assert any(x["type"] == "utsetting" for x in _U.tegninger())
assert any(p["t"] == "tekst" and p["tekst"] == "6643004,000" for p in _U.tegn({"id": "utsetting", "type": "utsetting", "skala": 100})["prim"])
print("Utsetting ok")

# terreng fra målepunkter: CSV med desimalkomma i kartkoordinater og LandXML, omregnet til prosjektet
import terrengimport as _ti
assert _ti.les_punkter("1;6643100,5;597970,2;12,3\n2;6643110,5;597990,2;13,1\n3 6643120 597975 14.0")[0][1] == (597990.2, 6643110.5, 13.1)
assert _ti.les_punkter("0,0,1\n10.5,0,2\n0,10,3")[1] == "xy"
_T = _ML()
_T.ny()
try:
    _T.terreng_fra_punkter("1;6643100;597970;12\n2;6643110;597990;13\n3;6643120;597975;14")
    raise AssertionError("kartkoordinater uten georeferanse skal feile")
except ValueError:
    pass
_T.sett_georeferanse("EPSG:25832", 597000.0, 6643000.0, 10.0, 0)
_tl = ["%d;%.3f;%.3f;%.3f" % (k, 6643000 + j, 597000 + i, 10 + 0.1 * i) for k, (i, j) in enumerate(((i, j) for i in range(-10, 31, 5) for j in range(-10, 31, 5)), 1)]
_tr = _T.terreng_fra_punkter("\n".join(x.replace(".", ",") for x in _tl))[0]
assert _tr["kart"] and _tr["punkter"] == 81 and abs(_T.terrenghoyde(10, 5) - 1.0) < 0.01
_tx = '<LandXML xmlns="http://www.landxml.org/schema/LandXML-1.2"><Surfaces><Surface><Definition><Pnts>' + "".join(
    f'<P id="{n}">{6643000 + b_} {597000 + a} {10 + 0.05 * b_}</P>' for n, (a, b_) in enumerate(((0, 0), (20, 0), (20, 20), (0, 20), (10, 10)), 1)) + "</Pnts></Definition></Surface></Surfaces></LandXML>"
_T.terreng_fra_punkter(_tx)
assert abs(_T.terrenghoyde(10, 20) - 1.0) < 0.05 and abs(_T.terrenghoyde(10, 0)) < 0.05
print("Terreng fra målepunkter ok")

# brannceller: rom i celler, skillevegg og dør mellom cellene sjekkes, ytterveggene regnes ikke som skiller
_B = _ML()
_B.ny()
_be = _B.etasjer()[0]["id"]
_bt = {x["navn"]: x["id"] for x in _B.status()["typer"]}
for _a, _b in [((0, 0), (10, 0)), ((10, 0), (10, 6)), ((10, 6), (0, 6)), ((0, 6), (0, 0))]:
    _B.vegg(_a, _b, _be, _bt["Yttervegg bindingsverk 198"])
_bw = _B.vegg((5, 0), (5, 6), _be, _bt["Innervegg 98"])
_bw = (_bw[0] if isinstance(_bw, tuple) else _bw)["id"]
_bd = _B.aapning(_bw, 3.0, 0.9, 2.1, 0.0, "dor", _bt["Innerdør 9×21"])[0]["id"]
_bg = lambda r: (r[0] if isinstance(r, tuple) else r)["id"]
_br1 = _bg(_B.rom([(0.2, 0.2), (4.95, 0.2), (4.95, 5.8), (0.2, 5.8)], _be, "Leilighet A"))
_br2 = _bg(_B.rom([(5.05, 0.2), (9.8, 0.2), (9.8, 5.8), (5.05, 5.8)], _be, "Leilighet B"))
_B.sett_branncelle([_br1], "BC1", "Boenhet", "EI 60")
_B.sett_branncelle([_br2], "BC2", "Boenhet", "EI 60")
_bk = _B.brannkontroll()
assert [(f["del"], f["ok"]) for f in _bk["funn"]] == [("vegg", False), ("dør", False)], _bk
_B.sett_brannklasse([_bw], "EI 30")
assert _B.brannkontroll()["funn"][0]["melding"] == "Lavere enn EI 60"
_B.sett_brannklasse([_bw], "EI 60")
_B.sett_brannklasse([_bd], "EI2 30-Sa")
assert _B.brannkontroll()["feil"] == 0
assert any(x["type"] == "brannplan" for x in _B.tegninger())
_bp = _B.tegn({"id": "brann-" + _be, "type": "brannplan", "etasje": _be, "skala": 100})["prim"]
assert any(p.get("tekst") == "BC1 EI 60" for p in _bp) and any(p.get("farge") == "#dc2626" and p["t"] == "linje" for p in _bp)
print("Brannceller ok")

# rømningsavstand: gangavstand rundt veggen og gjennom døren, ikke gjennom veggen
_R = _ML()
_R.ny()
_re = _R.etasjer()[0]["id"]
_rt = {x["navn"]: x["id"] for x in _R.status()["typer"]}
_rg = lambda r: (r[0] if isinstance(r, tuple) else r)["id"]
_rw = [_rg(_R.vegg(_a, _b, _re, _rt["Yttervegg bindingsverk 198"])) for _a, _b in [((0, 0), (12, 0)), ((12, 0), (12, 8)), ((12, 8), (0, 8)), ((0, 8), (0, 0))]]
_ri = _rg(_R.vegg((6, 0), (6, 8), _re, _rt["Innervegg 98"]))
_R.aapning(_rw[0], 2.0, 1.0, 2.1, 0.0, "dor", _rt["Ytterdør"])
_rom1 = _rg(_R.rom([(0.2, 0.2), (5.95, 0.2), (5.95, 7.8), (0.2, 7.8)], _re, "Stue"))
_rom2 = _rg(_R.rom([(6.05, 0.2), (11.8, 0.2), (11.8, 7.8), (6.05, 7.8)], _re, "Sov"))
_ra = {r["navn"]: r for r in _R.romningsavstand()["rader"]}
assert _ra["Stue"]["ok"] and not _ra["Sov"]["naar"], _ra  # uten innerdør er det ingen vei ut av soverommet
_R.aapning(_ri, 6.0, 0.9, 2.1, 0.0, "dor", _rt["Innerdør 9×21"])
_ra = {r["navn"]: r for r in _R.romningsavstand()["rader"]}
assert _ra["Sov"]["naar"] and 12 < _ra["Sov"]["lengst"] < 17 and _ra["Sov"]["lengst"] > _ra["Stue"]["lengst"], _ra
_R.sett_romningsgrense(10)
assert not {r["navn"]: r for r in _R.romningsavstand()["rader"]}["Sov"]["ok"]
print("Rømningsavstand ok")

# parkering: plasser langs en linje som PARKING-rom, HC først, telles i lista og tegnes i planen
_K = _ML()
_K.ny()
_ke = _K.etasjer()[0]["id"]
_kr = _K.parkering((0, 0), (21, 0), _ke, 2.5, 5.0, 1, 2)[0]
assert _kr["antall"] == 6 and _kr["hc"] == 2 and abs(_kr["rest"] - 2.0) < 1e-6, _kr
assert _K.parkeringsliste()["antall"] == 6 and all(s.PredefinedType == "PARKING" for s in _K.f.by_type("IfcSpace"))
assert sum(1 for p in _K.tegn_plan(_ke, 1.2, False, "")["prim"] if p.get("tekst") == "HC") == 2
assert not _K.romningsavstand()["rader"]
print("Parkering ok")

# hullplan: rør og kanaler gjennom vegger får forslag med klaring, og hullene lages som utsparinger
_H = _ML()
_H.ny()
_he = _H.etasjer()[0]["id"]
_ht = {x["navn"]: x["id"] for x in _H.status()["typer"]}
_H.vegg((0, 0), (0, 6), _he, _ht["Betongvegg 200"])
_H.kanal([(-2, 3), (4, 3)], _he, "Tilluft", "rund", 0.16, 0.3, 0.2, 2.6, "kanal")
_H.kanal([(-2, 1), (4, 1)], _he, "Tilluft", "firkant", 0.16, 0.4, 0.2, 2.4, "kanal")
_hf = {x["form"]: x for x in _H.hullforslag()["rader"]}
assert _hf["rund"]["bredde"] == 0.26 and abs(_hf["rund"]["avstand"] - 3.0) < 1e-3 and abs(_hf["rund"]["underkant"] - 2.47) < 1e-3, _hf
assert (_hf["rektangel"]["bredde"], _hf["rektangel"]["hoyde"]) == (0.5, 0.3) and abs(_hf["rektangel"]["senter"] - 2.4) < 1e-3
assert _H.lag_hull()[0]["laget"] == 2 and _H.hullforslag()["mangler"] == 0 and len(_H.f.by_type("IfcOpeningElement")) == 2
assert any(x["type"] == "hullplan" for x in _H.tegninger())
print("Hullplan ok")

# bruksenhetsplan: enhetene i etasjen i farger med nummer og BRA, og tabell med sum
_E = _ML()
_E.ny()
_ee = _E.etasjer()[0]["id"]
_et = {x["navn"]: x["id"] for x in _E.status()["typer"]}
_eg = lambda r: (r[0] if isinstance(r, tuple) else r)["id"]
for _a, _b in [((0, 0), (12, 0)), ((12, 0), (12, 8)), ((12, 8), (0, 8)), ((0, 8), (0, 0))]:
    _E.vegg(_a, _b, _ee, _et["Yttervegg bindingsverk 198"])
_er1 = _eg(_E.rom([(0.2, 0.2), (5.95, 0.2), (5.95, 7.8), (0.2, 7.8)], _ee, "Stue A"))
_er2 = _eg(_E.rom([(6.05, 0.2), (11.8, 0.2), (11.8, 7.8), (6.05, 7.8)], _ee, "Stue B"))
assert not any(x["type"] == "enhetsplan" for x in _E.tegninger())
_E.bruksenhet([_er1], "Leilighet A")
_E.bruksenhet([_er2], "Leilighet B")
assert any(x["type"] == "enhetsplan" for x in _E.tegninger())
_ep = _E.tegn({"id": "enhet-" + _ee, "type": "enhetsplan", "etasje": _ee, "skala": 100})["prim"]
assert {p.get("tekst") for p in _ep} >= {"H0101", "H0102", "Sum"} and sum(1 for p in _ep if p["t"] == "flate" and p.get("lag") == "sone") >= 4
print("Bruksenhetsplan ok")

# stigeledning: loddrett rør fra plan 1 til taket i plan 2 får hull i dekket mellom
_S = _ML()
_S.ny()
_sE = _S.etasjer()
_st = {x["navn"]: x["id"] for x in _S.status()["typer"]}
_S.dekke([(0, 0), (8, 0), (8, 6), (0, 6)], _sE[1]["id"], _st["Dekke betong 220"])
_sr = _S.stigeledning((3, 3), _sE[0]["id"], _sE[1]["id"], "Spillvann", "rund", 0.11)[0]
assert abs(_sr["lengde"] - (_sE[1]["kote"] + _sE[1]["hoyde"] - _sE[0]["kote"])) < 1e-6
_sh = _S.hullforslag()["rader"]
assert len(_sh) == 1 and _sh[0]["del"] == "dekke" and abs(_sh[0]["bredde"] - 0.21) < 1e-6, _sh
assert _S.lag_hull()[0]["laget"] == 1 and _S.hullforslag()["mangler"] == 0
try:
    _S.stigeledning((3, 3), _sE[0]["id"], _sE[1]["id"], "Ukjent")
    raise AssertionError("ukjent system skal feile")
except ValueError:
    pass
print("Stigeledning ok")

# lydkontroll: vegg og dekke mellom bruksenheter sjekkes mot kravet
_L2 = _ML()
_L2.ny()
_lE = _L2.etasjer()
_lt = {x["navn"]: x["id"] for x in _L2.status()["typer"]}
_lg = lambda r: (r[0] if isinstance(r, tuple) else r)["id"]
for _le in (_lE[0]["id"], _lE[1]["id"]):
    for _a, _b in [((0, 0), (12, 0)), ((12, 0), (12, 8)), ((12, 8), (0, 8)), ((0, 8), (0, 0))]:
        _L2.vegg(_a, _b, _le, _lt["Yttervegg bindingsverk 198"])
_lw = _lg(_L2.vegg((6, 0), (6, 8), _lE[0]["id"], _lt["Lydvegg, doble stendere 2 × 70"]))
_ld = _lg(_L2.dekke([(0, 0), (12, 0), (12, 8), (0, 8)], _lE[1]["id"], _lt["Etasjeskille tre med lydhimling"]))
_la = _lg(_L2.rom([(0.2, 0.2), (5.9, 0.2), (5.9, 7.8), (0.2, 7.8)], _lE[0]["id"], "A"))
_lb = _lg(_L2.rom([(6.1, 0.2), (11.8, 0.2), (11.8, 7.8), (6.1, 7.8)], _lE[0]["id"], "B"))
_lc = _lg(_L2.rom([(0.2, 0.2), (11.8, 0.2), (11.8, 7.8), (0.2, 7.8)], _lE[1]["id"], "C"))
for _r in (_la, _lb, _lc):
    _L2.bruksenhet([_r], "E")
_lk = _L2.lydkontroll()
assert sorted(r["del"] for r in _lk["rader"]) == ["dekke", "dekke", "vegg"] and _lk["feil"] == 3, _lk
_L2.sett_lydklasse([_lw], "55")
_L2.sett_lydklasse([_ld], "R'w 58 dB")
assert _L2.lydkontroll()["feil"] == 0
_L2.sett_lydkrav(56)
assert [r["del"] for r in _L2.lydkontroll()["rader"] if not r["ok"]] == ["vegg"]
print("Lydkontroll ok")

# nøkkelplan på ark: fotavtrykket over tittelfeltet med utsnittet markert
_N = _ML()
_N.ny()
_ne = _N.etasjer()[0]["id"]
_nt = {x["navn"]: x["id"] for x in _N.status()["typer"]}
for _a, _b in [((0, 0), (20, 0)), ((20, 0), (20, 10)), ((20, 10), (0, 10)), ((0, 10), (0, 0))]:
    _N.vegg(_a, _b, _ne, _nt["Yttervegg bindingsverk 198"])
_N.ny_layout("A-101", "A3", [{"tegning": [x for x in _N.tegninger() if x["type"] == "plan"][0]["id"], "skala": 100}])
_nl = _N.layouter()["layouter"]
assert "data-nokkelplan" not in _N.svg_layout(_nl[0]["id"])["svg"]
_nl[0]["nokkelplan"] = True
_N.sett_layouter(_nl)
_ns = _N.svg_layout(_nl[0]["id"])["svg"]
assert "data-nokkelplan" in _ns and "#fca5a5" in _ns
print("Nøkkelplan ok")

# romkort: planutsnitt og tabell per rom
_R2 = _ML()
_R2.ny()
_r2e = _R2.etasjer()[0]["id"]
_r2 = _R2.rom([(0, 0), (4, 0), (4, 3), (0, 3)], _r2e, "Kontor")
_r2 = (_r2[0] if isinstance(_r2, tuple) else _r2)["id"]
_R2.sett_romkrav([_r2], {"bruk": "Kontor", "lux": "500"})
_rk = [x for x in _R2.tegninger() if x["type"] == "romkort"]
assert len(_rk) == 1 and _rk[0]["rom"] == _r2
_rp = _R2.tegn({**_rk[0], "skala": 50})["prim"]
assert any(p.get("tekst") == "Bruk: Kontor" for p in _rp) and any(p.get("tekst") == "01 Kontor" for p in _rp)
print("Romkort ok")

# arealplan: rommene i farger etter arealtype og sum per type
_A2 = _ML()
_A2.ny()
_a2e = _A2.etasjer()[0]["id"]
_a2g = lambda r: (r[0] if isinstance(r, tuple) else r)["id"]
_a21 = _a2g(_A2.rom([(0, 0), (6, 0), (6, 5), (0, 5)], _a2e, "Stue"))
_a22 = _a2g(_A2.rom([(6, 0), (9, 0), (9, 5), (6, 5)], _a2e, "Bod"))
_A2.endre_sone(_a22, {"kategori": "SPB"})
_as = _A2.tegn({"id": "areal-" + _a2e, "type": "arealplan", "etasje": _a2e, "skala": 100})["summer"]
assert abs(_as["BRA-i"] - 30.0) < 0.6 and abs(_as["BRA-e"] - 15.0) < 0.6, _as
print("Arealplan ok")

# universell utforming: snusirkel plasseres i badet der den får plass, ikke i et smalt WC
_U = _ML()
_U.ny()
_ue = _U.etasjer()[0]["id"]
_ug = lambda r: (r[0] if isinstance(r, tuple) else r)["id"]
_ub = _ug(_U.rom([(0, 0), (2.8, 0), (2.8, 2.8), (0, 2.8)], _ue, "Bad"))
_uw = _ug(_U.rom([(3, 0), (4.1, 0), (4.1, 2.8), (3, 2.8)], _ue, "WC"))
_U.endre_sone(_ub, {"kategori": "BAD"})
_U.endre_sone(_uw, {"kategori": "WC"})
_ur = _U.plasser_snusirkler()
assert _ur["plassert"] == 1 and _ur["mangler"] == ["WC"], _ur
assert [f["navn"] for f in _U.foresla_snusirkler()["forslag"]] == ["WC"]
_ud = [d for d in _U.tegninger() if d["type"] == "tilgjengelighetsplan"]
assert _ud and _U.tegn(_ud[0])["telling"]["mangler"] == 1
print("Universell utforming ok")

# IFC-kvalitet: sjekkliste i steg; stenderverk gir ikke falske funn, og retting av NS 3451 hever prosenten
_Q = _ML()
_Q.ny()
_qe = _Q.etasjer()[0]["id"]
_qt = {x["navn"]: x["id"] for x in _Q.status()["typer"]}
for _a, _b in [((0, 0), (6, 0)), ((6, 0), (6, 4)), ((6, 4), (0, 4)), ((0, 4), (0, 0))]:
    _Q.vegg(_a, _b, _qe, _qt["Yttervegg bindingsverk 198"])
_q1 = _Q.ifc_kvalitet()
_qp = {p["id"]: p for s in _q1["steg"] for p in s["punkter"]}
assert [s["id"] for s in _q1["steg"]][:2] == ["grunnlag", "struktur"] and not _q1["klar"], _q1
assert _qp["typer"]["ok"] and _qp["isexternal"]["ok"] and "ifc-form" not in _qp and "ifc-materiale" not in _qp, _qp.keys()
assert not _qp["ns3451"]["ok"] and _qp["ns3451"]["antall"] == 4
_Q.skriv_mengder(True)
_q2 = _Q.ifc_kvalitet()
assert {p["id"]: p for s in _q2["steg"] for p in s["punkter"]}["ns3451"]["ok"] and _q2["prosent"] > _q1["prosent"]
print("IFC-kvalitet ok")

# IFC-kvalitet per mottaker og som rapport
_qk = _Q.ifc_kvalitet("konstruktor")
_qki = [p["id"] for s in _qk["steg"] for p in s["punkter"]]
assert "analytisk" in _qki and "loadbearing" in _qki and "romnavn" not in _qki and "produkt" not in _qki, _qki
_qf = [p["id"] for s in _Q.ifc_kvalitet("fdv")["steg"] for p in s["punkter"]]
assert "produkt" in _qf and "loadbearing" not in _qf, _qf
import tempfile as _tf, os as _os
_qr = _os.path.join(_tf.mkdtemp(), "r.html")
assert _Q.ifc_kvalitet_rapport(_qr, "konstruktor", {"Grunnlag": "Basics"})["prosent"] == _qk["prosent"]
assert "Basics" in open(_qr, encoding="utf-8").read()
print("IFC-kvalitet per mottaker ok")

# IDS-krav fra sjekklisten og eksport for mottaker: IDS-fila kan leses og kontrolleres mot modellen
from ifctester import ids as _ids
_qd = _tf.mkdtemp()
_qx = _Q.eksporter_for_mottaker(_os.path.join(_qd, "Modell"), "konstruktor")
assert all(_os.path.exists(_qx[k]) for k in ("ifc", "ids", "rapport")), _qx
_qs = _ids.open(_qx["ids"])
assert any(getattr(r, "baseName", None) == "LoadBearing" for s in _qs.specifications for r in s.requirements)
_qk2 = _Q.ids_kontroll(_qx["ids"])
assert all(s["ok"] for s in _qk2["spesifikasjoner"] if s["gjelder"] and "Wall" in s["navn"] and "materiale" in s["navn"]), _qk2
print("IDS-krav fra IFC-kvalitet ok")

# forslag i IFC-kvalitet: navn og adresse fra prosjektinformasjonen, romkategori fra romnavnet, godkjennes før de brukes
_F = _ML()
_F.ny()
_fe = _F.etasjer()[0]["id"]
_fg = lambda r: (r[0] if isinstance(r, tuple) else r)["id"]
_fb = _fg(_F.rom([(0, 0), (3, 0), (3, 3), (0, 3)], _fe, "Bad"))
_fs = _fg(_F.rom([(3, 0), (7, 0), (7, 3), (3, 3)], _fe, "Stue"))
_F.sett_prosjektinfo({"byggnavn": "Eksempelhuset", "adresse": "Eksempelveien 1"})
_fn = _F.ifc_kvalitet_forslag("navn")["forslag"]
assert {x["navn"] for x in _fn} == {"Prosjektnavn", "Byggnavn", "Adresse i IFC"}, _fn
_F.bruk_ifc_kvalitet_forslag("navn", [x["id"] for x in _fn if x["navn"] == "Byggnavn"])
assert _F.f.by_type("IfcBuilding")[0].Name == "Eksempelhuset" and _F.f.by_type("IfcProject")[0].Name != "Eksempelhuset"
_fk = {x["id"]: x["kode"] for x in _F.ifc_kvalitet_forslag("romkategori")["forslag"]}
assert _fk == {_fb: "BAD", _fs: "OPP"}, _fk
_F.bruk_ifc_kvalitet_forslag("romkategori", [_fb])
assert _F.sone_info(_F.f.by_guid(_fb))["kategori"] == "BAD" and list(x["id"] for x in _F.ifc_kvalitet_forslag("romkategori")["forslag"]) == [_fs]
print("Forslag i IFC-kvalitet ok")

# høydekurver: kotelinjer fra terrengflaten, i situasjonsplanen
_H = _ML()
_H.ny()
_H.terreng([(-10, -10), (20, -10), (20, 15), (-10, 15)], [(-10, -10, 0.0), (20, -10, 3.0), (20, 15, 4.5), (-10, 15, 1.2), (5, 2, 2.0)])
_hk = _H.hoydekurver(0.5)
assert [k["z"] for k in _hk][:3] == [0.5, 1.0, 1.5] and any(k["tykk"] for k in _hk), [k["z"] for k in _hk]
_hd = [d for d in _H.tegninger() if d["type"] == "situasjon"]
assert _hd and any(p.get("farge") == "#8a6d4b" for p in _H.tegn(_hd[0])["prim"])
_H.sett_hoydekurver(False, 1.0)
assert not any(p.get("farge") == "#8a6d4b" for p in _H.tegn(_hd[0])["prim"]) and _H.hoydekurver_innstilling()["ekvidistanse"] == 1.0
print("Høydekurver ok")

# nord: veilederen og IFC-kvalitet minner på nord til det er bestemt
_N = _ML()
_N.ny()
_ne = _N.etasjer()[0]["id"]
_nt = {x["navn"]: x["id"] for x in _N.status()["typer"]}
_N.vegg((0, 0), (5, 0), _ne, _nt["Yttervegg bindingsverk 198"])
assert "nord" in [h["id"] for h in _N.veileder()["hint"]]
assert [p["ok"] for s in _N.ifc_kvalitet()["steg"] for p in s["punkter"] if p["id"] == "nord"] == [False]
_N.sett_prosjektinfo({"nordvinkel": 0})
assert "nord" not in [h["id"] for h in _N.veileder()["hint"]]
assert [p["ok"] for s in _N.ifc_kvalitet()["steg"] for p in s["punkter"] if p["id"] == "nord"] == [True]
print("Nord i veilederen ok")

# statikk: beregningskjernen mot håndberegning, tverrsnitt fra profilmål, lastgrunnlag og hele beregningen
from fem import Ramme as _Ra
from tverrsnitt import tverrsnitt as _ts
_r = _Ra(); _k1 = _r.knute((0, 0, 0)); _k2 = _r.knute((6, 0, 0)); _s = _r.stav(_k1, _k2, 210e9, 81e9, 5e-3, 8e-5, 2e-5, 1e-6)
_r.opplager(_k1, True, True, True, True, False, False); _r.opplager(_k2, False, True, True, False, False, False); _r.linjelast(_s, (0, 0, -10e3))
_rr = _r.los()
assert abs(_rr["staver"][0]["punkter"][5]["My"] - 45000) < 1 and abs(_rr["staver"][0]["punkter"][5]["dz"] + 5 * 10e3 * 6 ** 4 / (384 * 210e9 * 8e-5)) < 1e-6
_r = _Ra(); _k1 = _r.knute((0, 0, 0)); _k2 = _r.knute((3, 0, 0)); _r.stav(_k1, _k2, 210e9, 81e9, 5e-3, 8e-5, 8e-5, 1e-6); _r.opplager(_k1); _r.punktlast(_k2, (0, 0, -5e3))
assert abs(_r.los()["u"][_k2][2] + 5e3 * 27 / (3 * 210e9 * 8e-5)) < 1e-9
_h = _ts("HEB 200")
assert abs(_h["A"] / 100 - 78.1) < 0.1 and abs(_h["Iy"] / 1e4 - 5696) < 5 and abs(_h["Wply"] / 1e3 - 642.5) < 1
assert abs(_ts("KFHR 100x100x5")["A"] / 100 - 18.4) < 0.1
_S = _ML()
_S.ny()
_se = _S.etasjer()[0]["id"]
_S.sett_lastgrunnlag(sk0=3.5, Hg=300, dsk=1.0, skmaks=8.0, hoyde=550)
assert _S.lastgrunnlag()["sk"] == 6.5
_st = {x["navn"]: x["id"] for x in _S.status()["typer"]}
for _x in (0, 6):
    for _y in (0, 4):
        _S.profilsoyle((_x, _y), _se, "Limtre GL30c", "140×270", hoyde=2.7)
for _y in (0, 4):
    _S.profilbjelke((0, _y), (6, _y), _se, "Limtre GL30c", "140×450", overkant=3.0)
_S.dekke([(0, 0), (6, 0), (6, 4), (0, 4)], _S.etasjer()[1]["id"], _st["Dekke betong 220"])
_S.sett_statikk(vindAuto=False)
_sr = _S.statikk()
_sb = [d for d in _sr["deler"] if d["art"] == "bjelke"][0]
# hver bjelke bærer 2 m av dekket: 1,2·(5,18·2 + egenvekt) + 1,5·2·2 = 18,75 kN/m, M = qL²/8 = 84,4 kNm
assert abs(_sb["M"] - 84.4) < 0.5 and _sr["lastgrunnlag"][0]["egenlast"] == 5.18 and not _sr["ubaaret"], _sb
assert _sb["styrende"] == "nedbøyning" and not _sb["ok"]
print("Statikk ok")

# signering: statikken signeres av innlogget person, blir «endret» når modellen endres, og vises i tittelfelt og IFC
_sg = _S.signer("statikk", "Kari Nordmann", "RIB", "Eksempel Bygg AS", "999999999", "kari@example.com", "u1")
assert _sg["status"] == "gyldig"
_sa = {r["fag"]: r for r in _S.signaturer()}
assert _sa["statikk"]["status"] == "gyldig" and _sa["statikk"]["ansvarlig"] == "Eksempel Bygg AS" and _sa["brann"]["status"] == "usignert"
assert "Kari Nordmann (Eksempel Bygg AS)" in _S.signaturtekst()
_S.sett_statikklast([_sb["id"]], qLinje=5.0)
assert {r["fag"]: r for r in _S.signaturer()}["statikk"]["status"] == "endret"
assert any(h["id"] == "signatur-endret" for h in _S.veileder()["hint"])
assert "endret etter signering" in _S.signaturtekst(True)
_S.sett_statikklast([_sb["id"]], qLinje=0.0)
assert {r["fag"]: r for r in _S.signaturer()}["statikk"]["status"] == "gyldig"
import tempfile as _tf, os as _os
_sp = _os.path.join(_tf.mkdtemp(), "s.html"); _S.signaturrapport(_sp); assert "Kari Nordmann" in open(_sp, encoding="utf-8").read()
_S.fjern_signatur("statikk"); assert {r["fag"]: r for r in _S.signaturer()}["statikk"]["status"] == "usignert"
try:
    _S.signer("brann", "")
    raise AssertionError("uten navn skal ikke gå")
except ValueError:
    pass
print("Signering ok")

# visningsmaler: lag, pennsett, målestokk og snitthøyde for mange visninger
_V = _ML()
_V.ny()
_ve = _V.etasjer()[0]["id"]
_V.lagre_visning({"navn":"A","modus":"plan","etasje":_ve,"synligeLag":["Vegger"],"skala":50,"kutt":1.2})
_V.lagre_visning({"navn":"B","modus":"plan","etasje":_ve,"synligeLag":["Vegger","Møbler"],"skala":100})
_V.lagre_visning({"navn":"C","modus":"3d"})
r=_V.mal_fra_visning("A","Arbeidstegning"); assert r["maler"][0]["skala"]==50
r=_V.bruk_visningsmal("Arbeidstegning",["B","C"])
vb={v["navn"]:v for v in r["visninger"]}; assert vb["B"]["skala"]==50 and vb["B"]["mal"]=="Arbeidstegning" and vb["B"]["synligeLag"]==["Vegger"], vb
r=_V.lagre_visningsmal({"navn":"Arbeidstegning","skala":20,"synligeLag":["Vegger"]})
vb={v["navn"]:v for v in r["visninger"]}; assert vb["B"]["skala"]==20 and vb["C"]["skala"]==20
assert sorted(_V.visningsmaler()["maler"][0]["brukes"])==["A","B","C"]
_V.lagre_visning({**vb["B"],"skala":75}); vb={v["navn"]:v for v in _V.visninger()["visninger"]}; assert "mal" not in vb["B"] and vb["C"]["mal"]=="Arbeidstegning"
_V.slett_visningsmal("Arbeidstegning"); assert not _V.visningsmaler()["maler"] and all("mal" not in v for v in _V.visninger()["visninger"])
print("Visningsmaler ok")

# interiørarkitekt: produktinfo og møbelliste per produkt med rom og pris, farger på romflater og romkrav i romskjemaet
_I = _ML()
_I.ny()
_ie = _I.etasjer()[0]["id"]
_ity = {t["navn"]: t["id"] for t in _I.status()["typer"]}
for _a, _b in [((0, 0), (6, 0)), ((6, 0), (6, 4)), ((6, 4), (0, 4)), ((0, 4), (0, 0))]:
    _I.vegg(_a, _b, _ie, _ity["Yttervegg bindingsverk 198"])
_rid = _I.rom([(0, 0), (6, 0), (6, 4), (0, 4)], _ie, "Stue", "101")[0]["id"]
_so = [_I.objekt("Sofa 3-seter", (x, 2), _ie)[0]["id"] for x in (2, 4)]
_I.objekt("WC vegghengt", (20, 2), _ie)
_I.sett_produkt(_so, {"produsent": "Eksempelmøbler AS", "produkt": "Sofa Modell A", "pris": "12 990"})
_ml = _I.mobelliste()
_sr = [r for r in _ml["rader"] if r["produkt"] == "Sofa Modell A"]
assert len(_sr) == 1 and _sr[0]["antall"] == 2 and _sr[0]["rom"] == ["101 Stue"] and _sr[0]["sum"] == 25980, _ml
assert _ml["utenPris"] == 1 and _ml["sum"] == 25980
_I.sett_overflater([_rid], {"gulv": "Parkett eik 14"})
_I.sett_romfarger([_rid], {"vegg": {"kode": "Eksempel 0502", "farge": "#efe9dc"}, "gulv": {"farge": "#c8a070"}})
_I.lag_belegg([_rid])
_I.sett_romkrav([_rid], {"lux": "300"})
_rsk = _I.romskjema()["rader"][0]
assert _rsk["farger"]["vegg"]["kode"] == "Eksempel 0502" and _rsk["krav"]["lux"] == "300" and _rsk["mobler"] == [{"navn": "Sofa 3-seter", "antall": 2}], _rsk
try:
    _I.sett_romfarger([_rid], {"gulv": {"farge": "rød"}})
    raise AssertionError("ugyldig visningsfarge skal avvises")
except ValueError:
    pass
print("Interiørarkitekt ok")

# fliseplan: hele og kappede fliser, minste kapp og forslag til start som unngår smale kapp; linjer i plan
_fr = _I.rom([(10, 0), (12.3, 0), (12.3, 1.9), (10, 1.9)], _ie, "Bad", "102")[0]["id"]
_fp = _I.sett_fliseplan([_fr], 0.6, 0.6, 0.003, "hjorne")["fliser"][0]
assert _fp["hele"] == 9 and _fp["kappede"] == 7 and abs(_fp["minsteKapp"] - 0.091) < 0.002 and _fp["smal"] and _fp["forslag"], _fp
_fp2 = _I.sett_fliseplan([_fr], 0.6, 0.6, 0.003, _fp["forslag"]["start"], 0, _fp["forslag"]["forskyv"])["fliser"][0]
assert not _fp2["smal"], _fp2
assert any(q.get("el") == _fr for q in _I._fliser_plan(_I.f.by_guid(_ie))), "flisene tegnes i plan"
_I.sett_fliseplan([_fr], fjern=True)
assert _I.fliseplan(_I.f.by_guid(_fr)) is None
# landskap: rene 2D-symboler i plan
assert len(_L.landskap_symbol(_L.f.by_guid(_kid))) >= 4
print("Fliseplan ok")

# himlingsplan: egen tegning per etasje med raster fra himlingsplatene, høyde og lamper
_I.sett_overflater([_rid], {"himling": "Himlingsplater 600 × 600"})
_I.elpunkt("lampe", (3, 2), _ie)
_hd = [x for x in _I.tegninger() if x["type"] == "himlingsplan"]
assert _hd, "himlingsplan finnes når det er rom"
_ht = _I.tegn(_hd[0])
assert any(p["t"] == "tekst" and str(p["tekst"]).startswith("HT ") for p in _ht["prim"]) and any(p.get("lag") == "kutt" for p in _ht["prim"])
_hl = [r for r in _I.himlingsliste()["rader"] if r["id"] == _rid][0]
assert _hl["raster"]["bredde"] == 0.6 and _hl["plater"]["hele"] > 0, _hl
_I.sett_himlingsraster([_rid], 1.2, 0.6, "hjorne")
assert _I.himlingsraster(_I.f.by_guid(_rid))["egen"]
print("Himlingsplan ok")

# veggfliser: per vegg minus døren, bestilling med svinn, og samleliste for Lister
_vw = [_I.vegg(a, b, _ie, _ity["Innervegg 98"], None, "midt")[0]["id"] for a, b in [((20, 0), (22.4, 0)), ((22.4, 0), (22.4, 2)), ((22.4, 2), (20, 2)), ((20, 2), (20, 0))]]
_I.aapning(_vw[0], 0.8, 0.8, 2.1, 0, "dor")
_vr = _I.rom([(20, 0), (22.4, 0), (22.4, 2), (20, 2)], _ie, "Bad", "103")[0]["id"]
_vf = _I.sett_veggfliser([_vr], 0.3, 0.6, 0.002, None, "hjorne")["veggfliser"][0]
assert [v["vegg"] for v in _vf["vegger"]] == ["A", "B", "C", "D"], _vf
assert abs(_vf["areal"] - (2 * (2.4 + 2.0) * _vf["flisehoyde"] - 0.8 * 2.1)) < 0.05, _vf
assert _vf["bestilling"] >= _vf["hele"] + _vf["kappede"]
_vf2 = _I.sett_veggfliser([_vr], 0.3, 0.6, 0.002, 2.1, "hjorne")["veggfliser"][0]
assert _vf2["flisehoyde"] == 2.1 and _vf2["areal"] < _vf["areal"]
assert any(r["id"] == _vr and r["vegg"] for r in _I.fliser_og_himling()["fliser"])
print("Veggfliser ok")

# låste mål og lik avstand: delene i målekjeden flyttes så målene holder, også etter senere endringer
import ifcopenshell.util.placement as _upl
ve.M.ny()
_le2 = ve.M.etasjer()[0]["id"]
_ls = []
for _x in (0, 3, 7):
    _r = ve.M.soyle((_x, 0), _le2)
    _ls.append((_r[0] if isinstance(_r, tuple) else _r)["id"])
_lx = lambda g: round(float(_upl.get_local_placement(ve.M.f.by_guid(g).ObjectPlacement)[0][3]) * ve.M.skala, 3)
_lm = ve.M.lagre_annotasjon(_le2, "maal", [(0.1, -0.1), (3.1, -0.1), (7.1, -0.1), (0, -1)])["id"]
assert [s["lengde"] for s in ve.M.maallaas(_lm)["segmenter"]] == [3.0, 4.0]
ve.M.lik_avstand(_lm, True)
assert [_lx(g) for g in _ls] == [0.0, 3.5, 7.0], [_lx(g) for g in _ls]
ve.M.lik_avstand(_lm, False)
ve.M.laas_maal(_lm, 0, 2.0)
assert [_lx(g) for g in _ls] == [0.0, 2.0, 5.5]
_lr = ve.KOMMANDOER["flytt"]({"ids": [_ls[0]], "dx": 1.0, "dy": 0.0})
assert _lr.get("lastHele") and [_lx(g) for g in _ls] == [1.0, 3.0, 6.5], [_lx(g) for g in _ls]
ve.M.laas_maal(_lm, 0, laas=False)
assert ve.M.maallaas(_lm)["segmenter"][0]["laast"] is None
print("Låste mål ok")
