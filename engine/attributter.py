# Overføring av attributter mellom prosjekter (som ArchiCADs Attributtbehandler):
# hent tekststiler, linjetyper, lagkombinasjoner, grafiske overstyringer, målestiler, egne egenskaper,
# regelsett, tittelfelt og bygningsmaterialer fra en annen .vidarch- eller .ifc-fil.
import json
import os
import shutil
import tempfile
import zipfile

import ifcopenshell
import ifcopenshell.util.element as uel

# kategori -> (pset, nøkkel med liste/ordbok som slås sammen etter navn, eller None = hele settet byttes)
KATEGORIER = {
    "tekststiler": ("ViddeArch_Tekststiler", "Liste"),
    "linjetyper": ("ViddeArch_Linjetyper", "Liste"),
    "egenskaper": ("ViddeArch_Egenskaper", "Liste"),
    "lagkombinasjoner": ("ViddeArch_Lag", "Kombinasjoner"),
    "grafikk": ("ViddeArch_Grafikk", None),
    "maalstil": ("ViddeArch_Maalstil", None),
    "regler": ("ViddeArch_Regler", None),
    "tittelfelt": ("ViddeArch_Tittelfelt", None),
    "materialer": (None, None),
}
NAVN = {"tekststiler": "Tekststiler", "linjetyper": "Linjetyper", "egenskaper": "Egne egenskaper", "lagkombinasjoner": "Lagkombinasjoner",
        "grafikk": "Pennsett og grafiske overstyringer", "maalstil": "Målestil", "regler": "Regelsett", "tittelfelt": "Tittelfelt",
        "materialer": "Bygningsmaterialer"}


def _apne_kilde(sti):
    if not sti or not os.path.isfile(sti):
        raise ValueError("Fant ikke fila")
    d = None
    if zipfile.is_zipfile(sti):
        with zipfile.ZipFile(sti) as z:
            if "modell.ifc" not in z.namelist():
                raise ValueError("Fila er ikke et ViddeArch-prosjekt")
            d = tempfile.mkdtemp(prefix="vidattr-")
            ifc = os.path.join(d, "modell.ifc")
            with open(ifc, "wb") as fh:
                fh.write(z.read("modell.ifc"))
    else:
        ifc = sti
    try:
        f = ifcopenshell.open(ifc)
    except Exception:
        raise ValueError("Klarte ikke å lese fila som IFC")
    finally:
        if d:
            shutil.rmtree(d, ignore_errors=True)
    if not f.by_type("IfcProject"):
        raise ValueError("Fila har ikke noe prosjekt")
    return f


def _psett(f, navn):
    p = f.by_type("IfcProject")[0]
    d = dict(uel.get_pset(p, navn) or {})
    d.pop("id", None)
    return d


def _elementer(d, nokkel):
    """Gir {navn: verdi} for en liste med {navn: …} eller en ordbok."""
    try:
        v = json.loads(d.get(nokkel) or "null")
    except Exception:
        return {}
    if isinstance(v, list):
        return {str(x.get("navn")): x for x in v if isinstance(x, dict) and x.get("navn")}
    if isinstance(v, dict):
        return {str(k): x for k, x in v.items()}
    return {}


class Attributter:
    def _kilde_innhold(self, kf):
        ut = {}
        for kat, (pset, nokkel) in KATEGORIER.items():
            if kat == "materialer":
                egne = {m.Name for m in self.f.by_type("IfcMaterial")}
                navn = sorted({m.Name for m in kf.by_type("IfcMaterial") if m.Name})
                ut[kat] = {"navn": navn, "finnes": [n for n in navn if n in egne]}
                continue
            d = _psett(kf, pset)
            if not d:
                ut[kat] = {"navn": [], "finnes": []}
                continue
            if nokkel:
                kilde = _elementer(d, nokkel)
                egne = _elementer(_psett(self.f, pset), nokkel)
                ut[kat] = {"navn": sorted(kilde), "finnes": sorted(n for n in kilde if n in egne)}
            else:
                ut[kat] = {"navn": [NAVN[kat]], "finnes": [NAVN[kat]] if _psett(self.f, pset) else []}
        return ut

    def attributter_i_fil(self, sti):
        """Viser hva en annen prosjektfil inneholder av attributter, og hva som har samme navn her."""
        kf = _apne_kilde(sti)
        inn = self._kilde_innhold(kf)
        return {"kategorier": [{"id": k, "navn": NAVN[k], "elementer": v["navn"], "finnes": v["finnes"]} for k, v in inn.items() if v["navn"]]}

    def hent_attributter(self, sti, kategorier, erstatt=False):
        """Henter valgte attributter. Like navn beholdes som de er her, med mindre «erstatt» er valgt."""
        kf = _apne_kilde(sti)
        kat = [k for k in (kategorier or []) if k in KATEGORIER]
        if not kat:
            raise ValueError("Velg minst én type attributter")

        def fn():
            res = {}
            berort = set()
            p = self.f.by_type("IfcProject")[0]
            for k in kat:
                pset, nokkel = KATEGORIER[k]
                if k == "materialer":
                    n = 0
                    egne = {m.Name for m in self.f.by_type("IfcMaterial")}
                    for m in kf.by_type("IfcMaterial"):
                        if not m.Name or (m.Name in egne and not erstatt):
                            continue
                        d = self._mat_data(m)
                        if m.Name not in egne:
                            farge = self._mat_farge(m) or [0.8, 0.8, 0.8]
                            self._materiale(m.Name, d.get("kategori") or getattr(m, "Category", None) or "Annet", tuple(farge))
                        felt = {x: d.get(x) for x in ("id", "kategori", "beskrivelse", "produsent", "prioritet", "kollisjon", "lambda", "tetthet",
                                                       "varmekapasitet", "enhet", "ramme") if d.get(x) is not None}
                        felt["kilde"] = "Hentet fra annet prosjekt"
                        self._sett_mat_uten_historikk(m.Name, felt, berort)
                        n += 1
                    res[k] = n
                    continue
                kd = _psett(kf, pset)
                if not kd:
                    res[k] = 0
                    continue
                if nokkel is None:
                    if _psett(self.f, pset) and not erstatt:
                        res[k] = 0
                        continue
                    self._pset(p, pset, kd)
                    res[k] = 1
                    continue
                egen = _psett(self.f, pset)
                try:
                    egv = json.loads(egen.get(nokkel) or "null")
                except Exception:
                    egv = None
                kilde = _elementer(kd, nokkel)
                n = 0
                if isinstance(json.loads(kd.get(nokkel) or "null"), dict):
                    ny = dict(egv) if isinstance(egv, dict) else {}
                    for navn, v in kilde.items():
                        if navn not in ny or erstatt:
                            ny[navn] = v
                            n += 1
                else:
                    ny = list(egv) if isinstance(egv, list) else self._standardliste(k)
                    idx = {str(x.get("navn")): i for i, x in enumerate(ny) if isinstance(x, dict)}
                    for navn, v in kilde.items():
                        if navn in idx:
                            if erstatt:
                                ny[idx[navn]] = v
                                n += 1
                        else:
                            ny.append(v)
                            n += 1
                self._pset(p, pset, {nokkel: json.dumps(ny, ensure_ascii=False)})
                res[k] = n
            if not any(res.values()):
                raise ValueError("Ingenting nytt å hente – alt finnes allerede i prosjektet")
            return {"hentet": res}, berort
        return self.kjor(fn)[0]

    def _standardliste(self, kat):
        if kat == "tekststiler":
            return [dict(x) for x in self.tekststiler()["stiler"]]
        return []

    def _sett_mat_uten_historikk(self, navn, felt, berort):
        m = next((x for x in self.f.by_type("IfcMaterial") if x.Name == navn), None)
        if m is None:
            return
        d = dict(self._mat_data(m))
        data = {"id": felt.get("id", d.get("id")), "k": felt.get("kategori", d.get("kategori")), "besk": felt.get("beskrivelse", d.get("beskrivelse")),
                "produsent": felt.get("produsent", d.get("produsent")), "p": felt.get("prioritet", d.get("prioritet")),
                "kollisjon": felt.get("kollisjon", d.get("kollisjon")), "lam": felt.get("lambda", d.get("lambda")), "rho": felt.get("tetthet", d.get("tetthet")),
                "c": felt.get("varmekapasitet", d.get("varmekapasitet")), "e": felt.get("enhet", d.get("enhet")), "ramme": felt.get("ramme", d.get("ramme")),
                "kilde": felt.get("kilde", ""), "f": tuple(d.get("farge") or (0.8, 0.8, 0.8))}
        if data["k"]:
            m.Category = data["k"]
        if data["besk"] and hasattr(m, "Description"):
            m.Description = data["besk"]
        for el in self.f.by_type("IfcElement"):
            if any(lag["materiale"] == navn for lag in self._sjikt_av(el)):
                berort.add(el.GlobalId)
        self._mat_egenskaper(m, data)
