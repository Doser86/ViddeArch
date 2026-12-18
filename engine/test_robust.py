# ViddeArch – robusthetstest: hver tegnekommando kjøres med vanlige og vanskelige verdier.
# Kravet: enten virker kommandoen, eller den gir en forståelig melding (ValueError). Alt annet er en feil i programmet.
import sys
import os
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import viddearch_engine as ve  # noqa: E402

M = ve.M
K = ve.KOMMANDOER
M.ny()
st = M.status()
E = st["etasjer"][0]["id"]
TY = {t["navn"]: t["id"] for t in st["typer"]}
VEGG = next(v for k, v in TY.items() if "bindingsverk 198" in k)

firkant = [[0, 0], [6, 0], [6, 4], [0, 4]]
sloyfe = [[0, 0], [4, 4], [4, 0], [0, 4]]          # krysser seg selv
punkt = [[1, 1], [1, 1], [1, 1]]                  # alle punkter like
tom = []
bitte = [[0, 0], [0.001, 0], [0.001, 0.001]]
stor = [[0, 0], [1e5, 0], [1e5, 1e5], [0, 1e5]]

TILFELLER = [
    ("vegg", {"p1": [0, 0], "p2": [0, 0], "etasje": E, "type": VEGG}),
    ("vegg", {"p1": [0, 0], "p2": [0.0005, 0], "etasje": E, "type": VEGG}),
    ("vegg", {"p1": [0, 0], "p2": [6, 0], "etasje": E, "type": VEGG}),
    ("vegg", {"p1": [6, 0], "p2": [6, 4], "etasje": E, "type": VEGG}),
    ("vegg", {"p1": [6, 4], "p2": [0, 4], "etasje": E, "type": VEGG}),
    ("vegg", {"p1": [0, 4], "p2": [0, 0], "etasje": E, "type": VEGG}),
    ("vegg", {"p1": [0, 0], "p2": [3, 0], "etasje": E, "type": "finnes-ikke"}),
    ("dekke", {"punkter": firkant, "etasje": E}),
    ("dekke", {"punkter": sloyfe, "etasje": E}),
    ("dekke", {"punkter": punkt, "etasje": E}),
    ("dekke", {"punkter": tom, "etasje": E}),
    ("dekke", {"punkter": bitte, "etasje": E}),
    ("himling", {"punkter": firkant, "etasje": E, "hoyde": 2.4, "materiale": "Gips på stålprofiler (nedforet)"}),
    ("himling", {"punkter": sloyfe, "etasje": E}),
    ("himling", {"punkter": punkt, "etasje": E}),
    ("himling", {"punkter": firkant, "etasje": E, "materiale": "ukjent system"}),
    ("finnRom", {"punkt": [3, 2], "etasje": E}),
    ("finnRom", {"punkt": [50, 50], "etasje": E}),
    ("finnRomRef", {"punkt": [3, 2], "etasje": E}),
    ("finnRomRef", {"punkt": [50, 50], "etasje": E}),
    ("sone", {"punkter": firkant, "etasje": E, "navn": "Stue", "kategori": "OPP"}),
    ("sone", {"punkter": firkant, "etasje": E, "navn": "Dobbel"}),
    ("sone", {"punkter": sloyfe, "etasje": E, "navn": "Sløyfe"}),
    ("sone", {"punkter": punkt, "etasje": E}),
    ("sone", {"punkter": [[10, 0], [12, 0], [12, 2], [10, 2]], "etasje": E, "kategori": "FINNES-IKKE"}),
    ("profilbjelke", {"p1": [0, 0], "p2": [0, 0], "etasje": E}),
    ("profilbjelke", {"p1": [0, 0], "p2": [5, 0], "etasje": E, "system": "Stål HEB", "dim": "HEB 200"}),
    ("profilbjelke", {"p1": [0, 0], "p2": [5, 0], "etasje": E, "system": "Stål HEB", "dim": "HEB 999"}),
    ("profilbjelke", {"p1": [0, 0], "p2": [5, 0], "etasje": E, "system": "Finnes ikke", "dim": "1×1"}),
    ("profilbjelke", {"p1": [0, 0], "p2": [5, 0], "etasje": E, "system": "Betong rektangulær", "dim": "abc"}),
    ("profilbjelke", {"p1": [0, 0], "p2": [0, 0.0001], "etasje": E, "system": "Limtre GL30c", "dim": "115×360", "overkant": 2, "sluttkant": 2}),
    ("profilsoyle", {"punkt": [1, 1], "etasje": E, "system": "Betong rund", "dim": "Ø300"}),
    ("profilsoyle", {"punkt": [1, 1], "etasje": E, "system": "Betong rund", "dim": "Ø0"}),
    ("profilsoyle", {"punkt": [1, 1], "etasje": E, "system": "Stål KFHR (firkantrør)", "dim": "KFHR 100×100×5", "hoyde": 0}),
    ("profilsoyle", {"punkt": [1, 1], "etasje": E, "system": "Stål KFHR (firkantrør)", "dim": "KFHR 100×100×5", "hoyde": -3}),
    ("settMaterialegenskaper", {"navn": "Finnes ikke", "felt": {}}),
    ("settMaterialegenskaper", {"navn": "Gips 12,5", "felt": {"lambda": None, "tetthet": "", "prioritet": 5000}}),
    ("materialer", {}), ("materialliste", {}), ("skrivMaterialmengder", {}), ("arealerNs3940", {}), ("romkategorier", {}),
    ("profilsystemer", {}), ("himlingssystemer", {}),
    ("situasjonselement", {"art": "grense", "punkter": [[-5, -5], [20, -5], [20, 15], [-5, 15]]}),
    ("situasjonselement", {"art": "grense", "punkter": sloyfe}),
    ("situasjonselement", {"art": "nabobygg", "punkter": [[25, 0], [30, 0], [30, 5], [25, 5]], "navn": "Nabo", "hoyde": 7.5}),
    ("situasjonselement", {"art": "vei", "punkter": [[0, -8]]}),
    ("situasjonselement", {"art": "ukjent", "punkter": firkant}),
    ("grenseavstander", {}), ("veileder", {}),
    ("lagliste", {}), ("flyttTilLag", {"ids": ["finnesikke"], "navn": ""}), ("flyttTilLag", {"ids": ["finnesikke"], "navn": "A-Ny"}),
    ("settLaginnstilling", {"navn": "A-Ny", "nyttNavn": "A-Vegg ytter"}), ("lagreLagkombinasjon", {"navn": "Alle", "lag": []}), ("lagreLagkombinasjon", {"navn": "", "lag": []}),
    ("lagreLagkombinasjon", {"navn": "Min", "lag": ["A-Ny"]}), ("lagreLagkombinasjon", {"navn": "Min", "lag": None}),
    ("aapning", {"vegg": "finnesikke", "avstand": 1, "art": "dor", "bredde": 0.9, "hoyde": 2.1, "slag": "TULL"}),
    ("bruksenheter", {}), ("bruksenhet", {"rom": []}), ("bruksenhet", {"rom": ["finnesikke"]}), ("bruksenhet", {"rom": [VEGG]}), ("slettBruksenhet", {"id": "finnesikke"}),
    ("tak", {"punkter": [[0, 0], [10, 0], [10, 6], [0, 6]], "etasje": E, "taktype": "valm", "gavler": [1, 3]}), ("tak", {"punkter": [[0, 0], [10, 0], [10, 6], [0, 6]], "etasje": E, "taktype": "valm", "gavler": [0, 1, 2]}),
    ("annotasjon", {"etasje": E, "art": "detalj", "punkter": [[0, 0], [1, 1]], "ekstra": {"Nummer": "D9", "Skala": 5}}), ("tegninger", {}),
    ("lagreSnittdetalj", {"kilde": "finnesikke", "boks": [0, 0, 1, 1]}), ("lagreSnittdetalj", {"kilde": "plan-x", "boks": [0, 0, 0, 0]}), ("slettSnittdetalj", {"id": "finnesikke"}),
    ("angreTil", {"antall": 999}), ("angreTil", {"antall": -999}), ("angreTil", {"antall": "x"}), ("historikk", {}),
    ("avrundVegghjorne", {"id1": "finnesikke", "id2": "x", "radius": 1}), ("avrundVegghjorne", {"id1": "a", "id2": "a", "radius": 0}),
    ("trimLinje", {"id": "finnesikke", "punkt": [0, 0]}), ("trimLinje", {"punkt": [0, 0]}),
    ("nyttArbeidsark", {"navn": ""}), ("endreArbeidsark", {"id": "x", "navn": "y"}), ("slettArbeidsark", {"id": "x"}), ("planvisning", {"etasje": "finnesikke"}), ("annotasjon", {"etasje": "finnesikke", "art": "linje", "punkter": [[0, 0], [1, 1]]}),
    ("etikettTekst", {"punkt": [99, 99], "etasje": "finnesikke", "innhold": "sjikt"}),
    ("settMarkorer", {"snitt": "feil"}), ("settMarkorer", {}),
    ("nyttSnitt", {"navn": "x", "p1": [0, 0], "p2": [0.1, 0], "art": "fasade"}),
    ("hjornevindu", {"id1": "x", "id2": "y", "bredde1": 1, "bredde2": 1, "hoyde": 1}),
    ("bjelkehull", {"id": "x", "avstand": 1}), ("bjelkehull", {}),
    ("buetBjelke", {"p1": [0, 0], "p2": [1, 0], "p3": [2, 0], "etasje": "x"}),
    ("settNokkelnotater", {"liste": [{"kode": "A"}, {"kode": "A"}]}), ("settNokkelnotater", {"liste": None}),
    ("endreAapning", {"id": "x", "bredde": 1}),
    ("bueKant", {"id": "x", "indeks": 0, "punkt": [0, 0]}),
    ("endreAapning", {"id": "finnesikke", "sprosser": "2x2"}),
    ("endreAapning", {"id": "finnesikke", "foring": False, "terskel": 0.02}),
    ("leggBildePaaLayout", {"layout": "finnesikke", "data": "data:image/png;base64,AAAA"}), ("leggBildePaaLayout", {"layout": "x", "data": "tull"}),
    ("trekkInnDekke", {"id": "finnesikke"}), ("trekkInnDekke", {"id": VEGG}),
    ("trappehull", {}), ("trappehull", {"id": "finnesikke"}),
    ("visninger", {}), ("lagreVisning", {}), ("lagreVisning", {"visning": {"navn": "a", "modus": "plan"}}), ("slettVisning", {"navn": "finnesikke"}),
    ("endreTrapp", {"id": "finnesikke"}), ("endreTrapp", {"id": VEGG, "bredde": 1}), ("endreRekkverk", {"id": "finnesikke"}), ("endreRekkverk", {"id": VEGG, "hoyde": 1}),
    ("takvindu", {"punkt": [500, 500]}), ("takvindu", {"tak": "finnesikke", "punkt": [1, 1]}), ("takvindu", {"tak": VEGG, "punkt": [1, 1]}),
    ("tak", {"punkter": [[0, 0], [10, 0], [10, 4], [4, 4], [4, 10], [0, 10]], "etasje": E, "taktype": "saltak"}), ("tak", {"punkter": [[0, 0], [10, 0], [10, 4], [4, 4], [4, 10], [0, 10]], "etasje": E, "taktype": "valm"}), ("tak", {"punkter": [[4, 0], [8, 0], [8, 4], [12, 4], [12, 8], [8, 8], [8, 12], [4, 12], [4, 8], [0, 8], [0, 4], [4, 4]], "etasje": E, "taktype": "valm", "vinkel": 30}), ("endreTak", {"id": "finnesikke"}), ("endreTak", {"id": VEGG, "vinkel": 20}),
    ("typerFor", {"id": VEGG}), ("byttType", {"ids": ["finnesikke"], "type": VEGG}), ("byttType", {"ids": [], "type": "finnesikke"}), ("endreAapning", {"id": "finnesikke"}), ("endreAapning", {"id": VEGG, "bredde": 1}),
    ("juster", {"ids": [], "kant": "venstre"}), ("juster", {"ids": ["a", "b"], "kant": "tull"}), ("fordel", {"ids": ["a"]}), ("finn", {"klasse": "IfcWall"}), ("finn", {"materiale": "x", "egenskap": "FireRating", "verdi": "EI"}), ("las", {"ids": ["finnesikke"]}), ("avrundHjorner", {"id": "finnesikke", "radius": 1}), ("avrundHjorner", {"id": VEGG, "radius": 0}),
    ("endreOmriss", {"id": "finnesikke", "punkter": []}), ("endreOmriss", {"id": VEGG, "punkter": [[0, 0], [1, 0], [1, 1]]}), ("forskyvKant", {"id": "", "indeks": 0, "avstand": 1}),
    ("endreAnnotasjon", {"id": "finnesikke", "tekst": "x"}), ("endreAnnotasjon", {"id": VEGG, "tekst": "x"}),
    ("sonegrense", {"punkter": [], "etasje": E}), ("sonegrense", {"punkter": [[0, 0]], "etasje": E}), ("sonegrense", {"punkter": [[0, 0], [0, 0.01]], "etasje": E}), ("sonegrense", {"punkter": [[1, 1], [2, 2]], "etasje": "finnesikke"}), ("sonegrense", {"punkter": [[1, 1], [3, 1]], "etasje": E}),
    ("pennsett", {}), ("settPennsett", {"navn": "X"}), ("settPennsett", {"navn": "Arkitekt 1:50"}), ("settOverstyringer", {"regler": [{"navn": ""}]}),
    ("settOverstyringer", {"regler": [{"navn": "a", "fyll": "rød"}]}), ("settOverstyringer", {"regler": [{"navn": "a", "klasse": "IfcWall", "egenskap": "FireRating", "fyll": "#ff0000"}]}),
    ("tegnSvg", {"tegning": {"id": "situasjon", "type": "situasjon", "navn": "Situasjonsplan"}, "ark": True, "skala": 500, "format": "A3", "felt": {"arealtabell": "1"}}),
    ("tittelfeltForhandsvis", {"mal": {"navn": "x", "kolonner": [50, 50], "rader": [{"hoyde": 10, "celler": [{"felt": "prosjekt", "spenn": 5, "radspenn": 9}]}]}}),
    ("settTittelfeltmaler", {"egne": [{"navn": "", "kolonner": [], "rader": []}], "aktiv": "x"}),
    ("tak", {"punkter": sloyfe, "etasje": E}),
    ("tak", {"punkter": firkant, "etasje": E}),
    ("hull", {"punkter": punkt, "etasje": E}),
    ("profilsoyle", {"punkt": [1, 1], "etasje": E, "system": "Stål IPE", "dim": "IPE 7"}),
    ("vegg", {"p1": [0, 0], "p2": [1e5, 0], "etasje": E, "type": VEGG}),
    ("endreSone", {"id": "finnes-ikke", "felt": {"navn": "x"}}),
    ("slett", {"ids": ["finnes-ikke"]}),
    # nye verktøy (0.98–0.121): feil inndata skal gi forklaring, ikke krasj
    ("takrenner", {"id": "finnesikke"}), ("takrenner", {"id": VEGG}), ("fjernTakrenner", {"id": VEGG}),
    ("skorstein", {"punkt": [1, 1], "etasje": E, "bredde": 0.1}), ("skorstein", {"punkt": [1, 1], "etasje": E, "lop": 0.9}), ("skorstein", {"punkt": [1, 1], "etasje": "x"}),
    ("endreSkorstein", {"id": VEGG, "bredde": 1}), ("endreSkorstein", {"id": "finnesikke"}),
    ("solceller", {"id": VEGG}), ("solceller", {"id": "finnesikke"}), ("fjernSolceller", {"id": VEGG}),
    ("trapperekkverk", {"id": VEGG}), ("trapperekkverk", {"id": "finnesikke"}), ("fjernTrapperekkverk", {"id": VEGG}),
    ("fundament", {"ids": []}), ("fundament", {"ids": ["finnesikke"]}), ("fundament", {"ids": [VEGG], "dybde": 0}),
    ("balkong", {"punkter": [[0, 0], [1, 0]], "etasje": E}), ("balkong", {"punkter": [[0, 0], [2, 0], [2, 2], [0, 2]], "etasje": E, "fylling": "tull"}),
    ("attikk", {"id": VEGG}), ("attikk", {"id": "finnesikke"}), ("fjernAttikk", {"id": VEGG}),
    ("sjakt", {"punkter": [[0, 0], [1, 0], [1, 1]], "fra": "x"}), ("sjakt", {"punkter": [[500, 500], [501, 500], [501, 501]], "fra": E}),
    ("kantbord", {"id": VEGG}), ("kantbord", {"id": "finnesikke"}), ("fjernKantbord", {"id": VEGG}),
    ("kjokkenrad", {"p1": [0, 0], "p2": [0.1, 0], "etasje": E}), ("kjokkenrad", {"p1": [0, 0], "p2": [3, 0], "etasje": "x"}),
    ("forskyv", {"ids": ["finnesikke"], "avstand": 1}),
    ("egenskapsdefinisjoner", {}), ("settEgenskapsdefinisjoner", {"liste": [{"navn": "", "gruppe": ""}]}),
    ("takopplett", {"punkt": [500, 500]}),
]


def kjor(cmd, a):
    fn = K.get(cmd)
    if fn is None:
        return "mangler", "kommandoen finnes ikke"
    try:
        fn(a)
        return "ok", ""
    except ValueError as e:
        return "melding", str(e)
    except RuntimeError as e:  # samme omgjøring som i motorens hovedløkke
        if "not found" in str(e):
            return "melding", "Delen finnes ikke lenger"
        return "FEIL", f"{type(e).__name__}: {e}\n{traceback.format_exc()[-600:]}"
    except Exception as e:  # noqa: BLE001 – dette er feilene vi leter etter
        return "FEIL", f"{type(e).__name__}: {e}\n{traceback.format_exc()[-600:]}"


feil = 0
for cmd, a in TILFELLER:
    res, txt = kjor(cmd, a)
    if res in ("FEIL", "mangler"):
        feil += 1
    print(f"{res:8s} {cmd:24s} {txt.splitlines()[0] if txt else ''}")
    if res == "FEIL":
        print("        " + txt.replace("\n", "\n        "))
print(f"\n{feil} uventede feil")
sys.exit(1 if feil else 0)
