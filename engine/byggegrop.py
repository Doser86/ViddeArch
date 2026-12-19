# ViddeArch – byggegrop: terrenget graves ut under bygget med flat bunn, arbeidsrom rundt bygget og skråninger opp
# til eksisterende terreng. Gropen skjæres inn i terrengmodellen, og volumet regnes mot terrenget før utgravingen.
# Skråningen oppgis som horisontal lengde per meter høyde (1,0 = 1:1). Veiledende – geoteknikeren bestemmer skråningene.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import math

import ifcopenshell.util.element as uel

PSET = "ViddeArch_Byggegrop"


class Byggegrop:
    def byggegrop_data(self):
        p = self.f.by_type("IfcProject")[0]
        d = uel.get_pset(p, PSET) or {}
        if not d.get("Omriss"):
            return None
        return {"omriss": [tuple(map(float, x.split(","))) for x in str(d["Omriss"]).split(";") if x], "bunnkote": float(d["Bunnkote"]),
                "arbeidsrom": float(d.get("Arbeidsrom") or 0.5), "skraning": float(d.get("Skraning") or 1.0),
                "volum": float(d.get("Volum") or 0.0), "areal": float(d.get("Bunnareal") or 0.0), "toppareal": float(d.get("Toppareal") or 0.0)}

    def _grop_geometri(self, d):
        from shapely.geometry import Polygon
        bunn = Polygon(d["omriss"]).buffer(d["arbeidsrom"], join_style=2)
        return bunn

    def _grop_z(self, bunn, d, x, y):
        from shapely.geometry import Point
        p = Point(x, y)
        avst = 0.0 if bunn.contains(p) else bunn.exterior.distance(p)
        return d["bunnkote"] + avst / max(d["skraning"], 0.05)

    def _byggegrop_juster(self, alle, hoyde, poly):
        d = self.byggegrop_data()
        if not d:
            return alle
        bunn = self._grop_geometri(d)
        zmaks = max(p[2] for p in alle)
        nye = []
        # ringer fra bunnen og ut til skråningen har nådd over det høyeste terrenget
        dmaks = min(40.0, max(0.0, (zmaks - d["bunnkote"]) * d["skraning"]) + 0.5)
        avst = 0.0
        while avst <= dmaks + 1e-9:
            ring = bunn.buffer(avst, join_style=2) if avst > 0 else bunn
            for g in getattr(ring, "geoms", [ring]):
                kant = g.exterior
                n = max(8, int(kant.length / 1.0))
                for i in range(n):
                    q = kant.interpolate(i * kant.length / n)
                    if poly.contains(q):
                        nye.append((q.x, q.y))
            avst += 0.5 if avst < 3 else 1.0
        ut = []
        for x, y, z in alle:
            ut.append((x, y, min(z, self._grop_z(bunn, d, x, y))))
        for x, y in nye:
            if all(math.hypot(x - a, y - b) > 0.2 for a, b, _ in ut[-60:]):
                ut.append((x, y, min(hoyde(x, y), self._grop_z(bunn, d, x, y))))
        return ut

    def byggegrop(self, punkter=None, bunnkote=None, arbeidsrom=0.5, skraning=1.0):
        """Lager (eller endrer) byggegropen. Uten punkter brukes bygningens fotavtrykk; uten bunnkote laveste etasje − 0,3 m."""
        from shapely.geometry import Polygon
        t = self._terreng()
        if t is None:
            raise ValueError("Tegn terrenget først")
        if punkter:
            omr = [tuple(map(float, p[:2])) for p in punkter]
        else:
            fot = self.fotavtrykk()
            if fot is None or fot.is_empty:
                raise ValueError("Fant ikke bygget – tegn yttervegger først, eller tegn omrisset av gropen")
            hoved = max(getattr(fot, "geoms", [fot]), key=lambda g: g.area)
            omr = [tuple(c) for c in list(hoved.exterior.coords)[:-1]]
        if Polygon(omr).area < 1:
            raise ValueError("Gropen er for liten")
        if not (0 <= float(arbeidsrom) <= 5):
            raise ValueError("Arbeidsrommet må være mellom 0 og 5 m")
        if not (0.1 <= float(skraning) <= 5):
            raise ValueError("Skråningen må være mellom 1:0,1 og 1:5")
        if bunnkote is None:
            e = self.etasjer()
            bunnkote = min(float(x.get("kote", 0.0)) for x in e) - 0.3 if e else -0.3
        dt = uel.get_pset(t, "ViddeArch_Terreng") or {}
        tomriss = [tuple(map(float, x.split(","))) for x in str(dt.get("Omriss") or "").split(";") if x]
        tpunkter = [tuple(map(float, x.split(","))) for x in str(dt.get("Punkter") or "").split(";") if x]
        tyk = float(dt.get("Tykkelse") or 1.0)
        d = {"omriss": omr, "bunnkote": float(bunnkote), "arbeidsrom": float(arbeidsrom), "skraning": float(skraning)}
        # volumet mot terrenget før gropen (eventuell gammel grop holdes utenfor)
        p = self.f.by_type("IfcProject")[0]
        gml = uel.get_pset(p, PSET)
        uten = self._grop_volum(d, tpunkter, tomriss)

        def fn():
            self._pset(p, PSET, {"Omriss": ";".join(f"{x:.3f},{y:.3f}" for x, y in omr), "Bunnkote": d["bunnkote"], "Arbeidsrom": d["arbeidsrom"],
                                 "Skraning": d["skraning"], "Volum": uten["volum"], "Bunnareal": uten["bunnareal"], "Toppareal": uten["toppareal"]})
            return {}, set()
        self.kjor(fn)
        r = self.terreng(tomriss, tpunkter, tyk)
        return {**r[0], **uten}, r[1]

    def fjern_byggegrop(self):
        import ifcopenshell.api
        p = self.f.by_type("IfcProject")[0]
        t = self._terreng()
        dt = (uel.get_pset(t, "ViddeArch_Terreng") or {}) if t is not None else {}

        def fn():
            d = uel.get_pset(p, PSET, should_inherit=False)
            if d:
                ifcopenshell.api.run("pset.remove_pset", self.f, product=p, pset=self.f.by_id(d["id"]))
            return {}, set()
        self.kjor(fn)
        if t is None or not dt.get("Omriss"):
            return {}, set()
        return self.terreng([tuple(map(float, x.split(","))) for x in str(dt["Omriss"]).split(";") if x],
                            [tuple(map(float, x.split(","))) for x in str(dt.get("Punkter") or "").split(";") if x], float(dt.get("Tykkelse") or 1.0))

    def _grop_volum(self, d, tpunkter, tomriss, rute=0.5):
        """Uttak (m³) mellom terrenget og gropen, i et rutenett. Terrenget regnes som før gropen (fra høydepunktene)."""
        import numpy as np
        from shapely.geometry import Polygon, Point
        bunn = self._grop_geometri(d)
        try:
            z0 = float(self.prosjektinfo().get("terreng") or 0.0)
        except Exception:
            z0 = 0.0

        def hoyde(x, y):
            if not tpunkter:
                return z0
            w = [(1 / max(math.hypot(x - a, y - b), 0.05) ** 2, c) for a, b, c in tpunkter]
            return sum(a * c for a, c in w) / sum(a for a, _ in w)
        zmaks = max([p[2] for p in tpunkter] + [z0])
        ytre = bunn.buffer(max(0.0, (zmaks - d["bunnkote"]) * d["skraning"]) + 0.5, join_style=2)
        tp = Polygon(tomriss) if tomriss else None
        x0, y0, x1, y1 = ytre.bounds
        vol = 0.0
        topp = 0.0
        for x in np.arange(x0 + rute / 2, x1, rute):
            for y in np.arange(y0 + rute / 2, y1, rute):
                if tp is not None and not tp.contains(Point(x, y)):
                    continue
                dz = hoyde(x, y) - self._grop_z(bunn, d, x, y)
                if dz > 0:
                    vol += dz * rute * rute
                    topp += rute * rute
        return {"volum": round(vol, 1), "bunnareal": round(bunn.area, 1), "toppareal": round(topp, 1)}
