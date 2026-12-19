# ViddeArch – lastgrunnlag for statikk: egenlast fra sjiktene, nyttelast etter kategori, snølast og vindlast for stedet.
# Snø: karakteristisk snølast på mark regnes ut av grunnverdien for kommunen, høyden over havet og tilleggene for
# høyde (verdiene for kommunen legges inn av den som prosjekterer), med formfaktor etter takvinkel.
# Vind: basisvindhastigheten for kommunen, terrengkategori og høyde gir vindkasthastighetstrykket qp(z).
# Nyttelast: karakteristiske verdier per kategori (kan endres). Egne formler – ingen tekst eller tabeller fra standardene.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import math
import ifcopenshell.util.element as uel

PSET = "ViddeArch_Lastgrunnlag"
PSET_KAT = "ViddeArch_Nyttelast"
G = 9.81

# nyttelastkategorier: navn, qk (kN/m²), Qk (kN), ψ0, ψ1, ψ2
KATEGORIER = {
    "A": ("Boliger (gulv)", 2.0, 2.0, 0.7, 0.5, 0.3),
    "A-trapp": ("Boliger (trapper)", 3.0, 2.0, 0.7, 0.5, 0.3),
    "A-balkong": ("Boliger (balkonger)", 4.0, 2.0, 0.7, 0.5, 0.3),
    "B": ("Kontorer", 3.0, 2.0, 0.7, 0.5, 0.3),
    "C1": ("Forsamling med bord (kafé, skole)", 2.5, 3.0, 0.7, 0.7, 0.6),
    "C2": ("Forsamling med faste seter", 4.0, 4.0, 0.7, 0.7, 0.6),
    "C3": ("Forsamling uten hindringer (museum, korridor)", 5.0, 4.0, 0.7, 0.7, 0.6),
    "C4": ("Fysisk aktivitet (treningssal, scene)", 5.0, 7.0, 0.7, 0.7, 0.6),
    "C5": ("Store folkemengder", 5.0, 4.5, 0.7, 0.7, 0.6),
    "D1": ("Butikker", 4.0, 4.0, 0.7, 0.7, 0.6),
    "E1": ("Lager", 7.5, 7.0, 1.0, 0.9, 0.8),
    "F": ("Garasje, lette kjøretøy", 2.5, 20.0, 0.7, 0.7, 0.6),
    "H": ("Tak (kun vedlikehold)", 0.0, 1.0, 0.0, 0.0, 0.0),
}
# terrengkategorier: z0 (m), zmin (m)
TERRENG = {0: (0.003, 2.0), 1: (0.01, 2.0), 2: (0.05, 4.0), 3: (0.3, 8.0), 4: (1.0, 16.0)}
TERRENG_NAVN = {0: "Hav og kyst", 1: "Innsjø og flatt land uten hindringer", 2: "Lav vegetasjon og spredte hindringer", 3: "Forsteder, skog og spredt bebyggelse",
                4: "By med tett og høy bebyggelse"}
STANDARD = {"kommune": "", "hoyde": None, "sk0": 3.5, "Hg": 300.0, "dsk": 1.0, "skmaks": None, "vb0": 26.0, "terreng": 2, "cdir": 1.0, "cseason": 1.0, "co": 1.0,
            "ce": 1.0, "ct": 1.0, "konsekvensklasse": 2, "kategori": "A"}


class Lastgrunnlag:
    def lastgrunnlag(self):
        d = uel.get_pset(self.f.by_type("IfcProject")[0], PSET) or {}
        ut = {}
        for k, v in STANDARD.items():
            x = d.get(k[0].upper() + k[1:])
            ut[k] = v if x is None or x == "" else (str(x) if isinstance(v, str) else (int(x) if k in ("terreng", "konsekvensklasse") else float(x)))
        if ut["hoyde"] is None:
            try:
                k0 = self.prosjektinfo().get("kote0")
                ut["hoyde"] = float(k0) if k0 is not None else 0.0
            except Exception:
                ut["hoyde"] = 0.0
        ut["sk"] = self.snolast_mark(ut)
        ut["qpTak"] = round(self.vindtrykk(max(self._bygghoyde(), 1.0), ut), 3)
        ut["bygghoyde"] = round(self._bygghoyde(), 2)
        ut["kategorier"] = [{"id": k, "navn": v[0], "qk": v[1], "Qk": v[2], "psi": v[3:]} for k, v in KATEGORIER.items()]
        ut["terrengNavn"] = TERRENG_NAVN
        return ut

    def sett_lastgrunnlag(self, **v):
        ok = {}
        for k, x in v.items():
            if k not in STANDARD:
                continue
            if isinstance(STANDARD[k], str):
                if k == "kategori" and x not in KATEGORIER:
                    raise ValueError("Ukjent nyttelastkategori")
                ok[k[0].upper() + k[1:]] = str(x or "")
            else:
                if x in (None, ""):
                    ok[k[0].upper() + k[1:]] = None
                    continue
                x = float(x)
                grenser = {"sk0": (0, 20), "Hg": (0, 3000), "dsk": (0, 5), "skmaks": (0, 30), "vb0": (15, 50), "terreng": (0, 4), "hoyde": (-50, 3000),
                           "cdir": (0.5, 1.0), "cseason": (0.5, 1.0), "co": (0.5, 2.0), "ce": (0.5, 1.5), "ct": (0.5, 1.0), "konsekvensklasse": (1, 3)}
                lo, hi = grenser.get(k, (-1e9, 1e9))
                if not lo <= x <= hi:
                    raise ValueError(f"Verdien for {k} er utenfor rimelige grenser ({lo}–{hi})")
                ok[k[0].upper() + k[1:]] = int(x) if k in ("terreng", "konsekvensklasse") else x

        def fn():
            self._pset(self.f.by_type("IfcProject")[0], PSET, ok)
            return self.lastgrunnlag(), set()
        return self.kjor(fn)[0]

    def sett_nyttelastkategori(self, ids, kategori):
        if kategori not in KATEGORIER and kategori != "":
            raise ValueError("Ukjent nyttelastkategori")

        def fn():
            for g in ids:
                self._pset(self.f.by_guid(g), PSET_KAT, {"Kategori": kategori or None})
            return {"ids": list(ids)}, set()
        return self.kjor(fn)[0]

    # ---------------------------------------------------------------- snø
    @staticmethod
    def snolast_mark(lg):
        """sk = sk,0 over grensehøyden Hg økt med Δsk per påbegynte 100 m, høyst sk,maks."""
        H = float(lg.get("hoyde") or 0.0)
        sk = float(lg["sk0"])
        if H > float(lg["Hg"]):
            n = math.ceil((H - float(lg["Hg"])) / 100.0 - 1e-9)
            sk += n * float(lg["dsk"])
            if lg.get("skmaks"):
                sk = min(sk, float(lg["skmaks"]))
        return round(sk, 3)

    @staticmethod
    def formfaktor(vinkel):
        v = abs(float(vinkel or 0))
        return 0.8 if v <= 30 else (0.8 * (60 - v) / 30 if v < 60 else 0.0)

    def snolast_tak(self, vinkel, lg=None):
        lg = lg or self.lastgrunnlag()
        return round(self.formfaktor(vinkel) * lg["ce"] * lg["ct"] * lg["sk"], 3)

    # ---------------------------------------------------------------- vind
    @staticmethod
    def vindtrykk(z, lg):
        """Vindkasthastighetstrykk qp(z) i kN/m² for høyden z over terreng."""
        z0, zmin = TERRENG[int(lg["terreng"])]
        vb = float(lg["vb0"]) * float(lg["cdir"]) * float(lg["cseason"])
        H = float(lg.get("hoyde") or 0.0)
        # høyere enn 900 m over havet: litt høyere vind (forenklet høydefaktor)
        if H > 900:
            vb *= 1 + 0.001 * (H - 900)
        kr = 0.19 * (z0 / 0.05) ** 0.07
        ze = max(float(z), zmin)
        cr = kr * math.log(ze / z0)
        vm = cr * float(lg["co"]) * vb
        Iv = 1.0 / (float(lg["co"]) * math.log(ze / z0))
        rho = 1.25
        return (1 + 7 * Iv) * 0.5 * rho * vm ** 2 / 1000.0

    def _bygghoyde(self):
        zs = []
        for k in ("IfcWall", "IfcRoof", "IfcSlab", "IfcColumn"):
            for el in self.f.by_type(k):
                mh = self._mesh(el) if getattr(el, "Representation", None) else None
                if mh:
                    zs.append(float(mh[0][:, 2].max()))
        z0 = 0.0
        try:
            z0 = min(e["kote"] for e in self.etasjer())
        except Exception:
            pass
        return max(zs) - z0 if zs else 0.0

    # ---------------------------------------------------------------- egenlast og nyttelast for et dekke
    def egenlast_sjikt(self, el):
        """Egenlast (kN/m²) fra sjiktene i et dekke, tak eller en vegg: tykkelse × densitet. None når delen ikke har sjikt."""
        mat = uel.get_material(el, should_inherit=True)
        if mat is None:
            return None
        sett = mat.ForLayerSet if mat.is_a("IfcMaterialLayerSetUsage") else (mat if mat.is_a("IfcMaterialLayerSet") else None)
        if sett is None:
            return None
        q = 0.0
        for lag in sett.MaterialLayers:
            if lag.Material is None:
                continue
            d = self._mat_data(lag.Material) if hasattr(self, "_mat_data") else {}
            rho = d.get("tetthet") or 0.0
            ramme = d.get("ramme")
            if ramme and ramme.get("b") and ramme.get("cc"):
                andel = float(ramme["b"]) / max(float(ramme["cc"]), 1e-6)
                rho = andel * 470.0 + (1 - andel) * float(rho or 0)
            q += self.tilm(lag.LayerThickness) * float(rho or 0) * G / 1000.0
        return round(q, 3)

    def nyttelast_for(self, el, lg=None):
        """(kategori, qk, ψ) for et dekke: kategorien på dekket, ellers prosjektets standard; tak får H."""
        lg = lg or self.lastgrunnlag()
        k = (uel.get_pset(el, PSET_KAT) or {}).get("Kategori")
        if not k:
            k = "H" if uel.get_predefined_type(el) == "ROOF" else lg["kategori"]
        v = KATEGORIER.get(k, KATEGORIER["A"])
        return k, v[1], v[3:]
