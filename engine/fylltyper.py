# Fylltyper (som ArchiCADs vektorskraveringer): navngitte mønstre med én eller flere linjefamilier –
# vinkel, avstand, forskyvning og strekmønster – i modellmål (mm i virkeligheten) eller arkmål (mm på arket).
# Brukes av skravurverktøyet og kan knyttes til bygningsmaterialer, så sjiktene i snitt og plan får mønsteret.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import json
import math

import numpy as np
import ifcopenshell.util.element as uel

# avstand og strek i mm; «ark» = mm på arket (skaleres med målestokken), ellers mm i modellen
STANDARD = [
    {"navn": "Betong", "ark": False, "linjer": [{"vinkel": 45, "avstand": 100}]},
    {"navn": "Tre", "ark": False, "linjer": [{"vinkel": 30, "avstand": 50}]},
    {"navn": "Mur", "ark": False, "linjer": [{"vinkel": 45, "avstand": 50}]},
    {"navn": "Terreng", "ark": False, "linjer": [{"vinkel": 45, "avstand": 150}]},
    {"navn": "Fliser", "ark": False, "linjer": [{"vinkel": 0, "avstand": 300}, {"vinkel": 90, "avstand": 300}]},
    {"navn": "Kryss", "ark": False, "linjer": [{"vinkel": 45, "avstand": 100}, {"vinkel": -45, "avstand": 100}]},
    {"navn": "Teglforband", "ark": False, "linjer": [{"vinkel": 0, "avstand": 65}, {"vinkel": 90, "avstand": 125, "forskyvning": 0, "strek": [65, 65]}]},
    {"navn": "Parkett", "ark": False, "linjer": [{"vinkel": 0, "avstand": 140}, {"vinkel": 90, "avstand": 1200, "strek": [140, 140]}]},
    {"navn": "Stiplet 45°", "ark": True, "linjer": [{"vinkel": 45, "avstand": 2, "strek": [1, 1]}]},
    {"navn": "Prikker", "ark": True, "linjer": [{"vinkel": 0, "avstand": 1.5, "strek": [0.1, 1.4]}]},
]


class Fylltyper:
    def fylltyper(self):
        p = (self.f.by_type("IfcProject") or [None])[0] if self.f is not None else None
        d = (uel.get_pset(p, "ViddeArch_Fylltyper") or {}) if p is not None else {}
        try:
            egne = json.loads(d.get("Liste") or "[]")
        except Exception:
            egne = []
        faste = {x["navn"] for x in STANDARD}
        return {"typer": [dict(x, fast=True) for x in STANDARD] + [dict(x, fast=False) for x in egne if x.get("navn") not in faste]}

    def fylltype(self, navn):
        return next((x for x in self.fylltyper()["typer"] if x["navn"] == navn), None)

    def sett_fylltyper(self, egne):
        faste = {x["navn"] for x in STANDARD}
        ren, navn = [], set()
        for x in egne or []:
            n = str(x.get("navn") or "").strip()
            if not n:
                raise ValueError("Hver fylltype må ha et navn")
            if n in faste or n in navn:
                raise ValueError(f"Fylltypen «{n}» finnes allerede")
            navn.add(n)
            linjer = []
            for l in x.get("linjer") or []:
                try:
                    v = float(str(l.get("vinkel", 0)).replace(",", "."))
                    a = float(str(l.get("avstand", 0)).replace(",", "."))
                    fo = float(str(l.get("forskyvning", 0) or 0).replace(",", "."))
                    st = [float(str(s).replace(",", ".")) for s in (l.get("strek") or []) if str(s).strip() != ""]
                except ValueError:
                    raise ValueError("Linjene i fylltypen må ha tall for vinkel, avstand og strek")
                if a <= 0 or a > 100000:
                    raise ValueError("Avstanden mellom linjene må være større enn 0")
                if st and (len(st) % 2 or any(s < 0 for s in st) or sum(st) <= 0):
                    raise ValueError("Strekmønsteret må ha et partall verdier (strek, mellomrom …)")
                linjer.append({"vinkel": v, "avstand": a, "forskyvning": fo, **({"strek": st} if st else {})})
            if not linjer:
                raise ValueError("En fylltype må ha minst én linjefamilie")
            ren.append({"navn": n, "ark": bool(x.get("ark")), "linjer": linjer})

        def fn():
            self._pset(self.f.by_type("IfcProject")[0], "ViddeArch_Fylltyper", {"Liste": json.dumps(ren, ensure_ascii=False)})
            return {"typer": self.fylltyper()["typer"]}, set()
        return self.kjor(fn)[0]

    def fyll_linjer(self, poly, navn, skala=None, lag="skravur", el=None, maks=6000):
        """Linjestykkene til fylltypen innenfor polygonet (meter)."""
        from shapely.geometry import LineString
        ft = self.fylltype(navn)
        if ft is None:
            return []
        k = (float(skala or getattr(self, "_skala_naa", 100)) / 1000.0) if ft.get("ark") else 0.001
        x0, y0, x1, y1 = poly.bounds
        R = math.hypot(x1 - x0, y1 - y0) / 2 + 1e-6
        c = np.array([(x0 + x1) / 2, (y0 + y1) / 2])
        ut = []
        for fam in ft["linjer"]:
            a = float(fam["avstand"]) * k
            if a <= 0:
                continue
            v = math.radians(float(fam.get("vinkel", 0)))
            u = np.array([math.cos(v), math.sin(v)])
            n = np.array([-u[1], u[0]])
            fo = float(fam.get("forskyvning", 0)) * k
            strek = [float(s) * k for s in fam.get("strek") or []]
            per = sum(strek)
            # linjene ligger fast i forhold til origo, så mønsteret henger sammen mellom flater
            k0 = math.floor((c @ n - R) / a)
            k1 = math.ceil((c @ n + R) / a)
            if (k1 - k0) > maks:
                continue
            for j in range(k0, k1 + 1):
                o = n * (j * a) + u * (j * fo)
                s_c = float((c - o) @ u)
                A, B = o + u * (s_c - R), o + u * (s_c + R)
                L = LineString([tuple(A), tuple(B)]).intersection(poly)
                for g in getattr(L, "geoms", [L]):
                    if g.geom_type != "LineString" or g.length < 1e-5:
                        continue
                    p0, p1 = np.array(g.coords[0]), np.array(g.coords[-1])
                    if not strek or per <= 0:
                        ut.append({"t": "linje", "a": tuple(p0), "b": tuple(p1), "lag": lag, **({"el": el} if el else {})})
                        continue
                    t0, t1 = float((p0 - o) @ u), float((p1 - o) @ u)
                    if t1 < t0:
                        t0, t1 = t1, t0
                    t = math.floor(t0 / per) * per
                    tell = 0
                    while t < t1 and tell < 20000:
                        pos = t
                        for i_, s in enumerate(strek):
                            if i_ % 2 == 0 and s >= 0:
                                a_, b_ = max(pos, t0), min(pos + max(s, 1e-5), t1)
                                if b_ > a_:
                                    ut.append({"t": "linje", "a": tuple(o + u * a_), "b": tuple(o + u * b_), "lag": lag, **({"el": el} if el else {})})
                            pos += s
                        t += per
                        tell += 1
                    if len(ut) > 60000:
                        return ut
        return ut

    def materialets_fylltype(self, mat):
        if mat is None:
            return None
        d = uel.get_pset(mat, "ViddeArch_Materiale") or {}
        n = d.get("Fylltype")
        return n if n and self.fylltype(n) else None
