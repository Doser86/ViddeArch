# Takplan: bygget sett rett ovenfra (som i byggesøknader og ArchiCADs takplan), med takflater, møne og grater,
# fallpiler med takvinkel, piper, solceller og takrenner – og ytterveggene stiplet under taket.
import math
import numpy as np
from shapely.geometry import Polygon
from shapely.ops import unary_union


class Takplan:
    def takplan_def(self):
        if self.f is None or not self.f.by_type("IfcRoof"):
            return []
        return [{"id": "takplan", "type": "takplan", "navn": "Takplan"}]

    def tegn_takplan(self):
        prim = []
        klasser = ("IfcRoof", "IfcChimney", "IfcSolarDevice", "IfcPipeSegment", "IfcMember", "IfcWall", "IfcSlab", "IfcRailing", "IfcWindow")
        deler = []
        for kl in klasser:
            for el in self.f.by_type(kl):
                if self.skjult_lag(el):
                    continue
                mh = self._mesh(el)
                if not mh:
                    continue
                deler.append((float(mh[0][:, 2].max()), el, mh))
        # yttervegger under taket: stiplet omriss
        vegg = [Polygon(v[t][:, :2]) for _z, el, (v, f) in deler if el.is_a("IfcWall") for t in f]
        vegg = [p for p in vegg if p.is_valid and p.area > 1e-9]
        if vegg:
            u = unary_union(vegg)
            for g in getattr(u, "geoms", [u]):
                c = list(g.exterior.coords)
                for a, b in zip(c, c[1:]):
                    prim.append({"t": "linje", "a": a, "b": b, "lag": "projeksjon", "stiplet": True})
        # malerens metode: lavest først, høyest sist (det som ligger øverst dekker det under)
        piler = []  # fallpilene til slutt, så de ikke dekkes av solceller

        def rekke(d):
            el = d[1]
            if el.is_a("IfcRoof"):
                gruppe = 1
            elif el.is_a("IfcSolarDevice") or el.is_a("IfcChimney") or el.is_a("IfcMember") or (el.is_a("IfcPipeSegment") and getattr(el, "PredefinedType", None) == "GUTTER"):
                gruppe = 2  # ligger på eller ved taket: tegnes over takflatene
            else:
                gruppe = 0
            return (gruppe, d[0])
        for z, el, (v, f) in sorted([d for d in deler if not d[1].is_a("IfcWall")], key=rekke):
            p = v[f]
            n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
            L = np.linalg.norm(n, axis=1)
            opp = (n[:, 2] / np.maximum(L, 1e-12)) > 0.05
            tris = [Polygon(v[t][:, :2]) for t, o in zip(f, opp) if o]
            tris = [q for q in tris if q.is_valid and q.area > 1e-9]
            if not tris:
                continue
            flate = unary_union(tris)
            for g in getattr(flate, "geoms", [flate]):
                if g.geom_type == "Polygon":
                    prim.append({"t": "flate", "ytre": list(g.exterior.coords), "hull": [list(h.coords) for h in g.interiors], "fyll": "#ffffff", "lag": "projeksjon", "strek0": True, "el": el.GlobalId})
            for a, b in self._kanter(v, f):
                # bare kanter som ses ovenfra (ikke undersidens kanter rett under toppen)
                prim.append({"t": "linje", "a": (float(a[0]), float(a[1])), "b": (float(b[0]), float(b[1])), "lag": "kutt" if el.is_a("IfcRoof") else "projeksjon", "el": el.GlobalId})
            if el.is_a("IfcRoof"):
                piler += self._fallpiler(el)
        return {"prim": prim + piler, "navn": "Takplan", "type": "takplan"}

    def _fallpiler(self, tak):
        """Pil ned langs fallet midt på hver takflate, med vinkelen."""
        ut = []
        try:
            flater = self._takflater(tak)
        except Exception:
            return ut
        for F in flater:
            n = F["n"]
            h = np.array(n[:2], float)
            if np.linalg.norm(h) < 1e-6:
                continue
            ned = h / np.linalg.norm(h)  # vannrett ned langs fallet
            c = F["poly"].representative_point()
            m3 = F["o"] + F["u"] * c.x + F["v"] * c.y
            m = np.array([m3[0], m3[1]])
            a, b = m - ned * 0.6, m + ned * 0.6
            ut.append({"t": "linje", "a": tuple(a), "b": tuple(b), "lag": "maal"})
            s = np.array([-ned[1], ned[0]])
            ut.append({"t": "linje", "a": tuple(b), "b": tuple(b - ned * 0.2 + s * 0.1), "lag": "maal"})
            ut.append({"t": "linje", "a": tuple(b), "b": tuple(b - ned * 0.2 - s * 0.1), "lag": "maal"})
            vinkel = math.degrees(math.acos(min(1.0, float(n[2]))))
            ut.append({"t": "tekst", "p": tuple(m + s * 0.3), "tekst": f"{vinkel:.0f}°", "h": 2.5, "lag": "maal"})
        return ut
