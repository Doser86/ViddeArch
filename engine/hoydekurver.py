# ViddeArch – høydekurver: kotelinjer på terrenget i situasjonsplanen, beregnet fra terrengets egne trekanter
# (oversiden), med valgfri ekvidistanse. Hver femte kurve er tykkere og får kotetall.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import math
import numpy as np

PSET = "ViddeArch_Hoydekurver"


class Hoydekurver:
    def hoydekurver_innstilling(self):
        d = {}
        try:
            import ifcopenshell.util.element as uel
            d = uel.get_pset(self.f.by_type("IfcProject")[0], PSET) or {}
        except Exception:
            pass
        return {"vis": bool(d.get("Vis", True)), "ekvidistanse": float(d.get("Ekvidistanse") or 0.5)}

    def sett_hoydekurver(self, vis=True, ekvidistanse=0.5):
        e = max(0.05, min(10.0, float(ekvidistanse)))

        def fn():
            self._pset(self.f.by_type("IfcProject")[0], PSET, {"Vis": bool(vis), "Ekvidistanse": e})
            return {"vis": bool(vis), "ekvidistanse": e}, set()
        return self.kjor(fn)[0]

    def hoydekurver(self, ekvidistanse=None):
        """Kurvene: [{"z", "tykk", "segmenter": [[(x,y),(x,y)], …]}] fra oversiden av alle terrengflatene."""
        ek = float(ekvidistanse or self.hoydekurver_innstilling()["ekvidistanse"])
        terreng = [el for el in self.f.by_type("IfcGeographicElement") if getattr(el, "Representation", None)]
        if not terreng:
            return []
        tri = []
        for _, (klasse, v, f, el) in self._nett(terreng).items():
            if len(f) == 0:
                continue
            A, B, C = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
            n = np.cross(B - A, C - A)
            lengde = np.linalg.norm(n, axis=1) + 1e-12
            topp = (n[:, 2] / lengde) > 0.2  # bare oversiden
            tri.append(np.stack([A[topp], B[topp], C[topp]], axis=1))
        if not tri:
            return []
        T = np.concatenate(tri)
        zmin, zmax = float(T[:, :, 2].min()), float(T[:, :, 2].max())
        ut = []
        k0, k1 = math.ceil(zmin / ek - 1e-9), math.floor(zmax / ek + 1e-9)
        for k in range(k0, k1 + 1):
            z = k * ek
            seg = []
            for t in T:
                over = t[:, 2] > z
                if over.all() or (~over).all():
                    continue
                pts = []
                for i, j in ((0, 1), (1, 2), (2, 0)):
                    a, b = t[i], t[j]
                    if (a[2] > z) != (b[2] > z):
                        s = (z - a[2]) / (b[2] - a[2])
                        pts.append((float(a[0] + s * (b[0] - a[0])), float(a[1] + s * (b[1] - a[1]))))
                if len(pts) == 2 and math.dist(pts[0], pts[1]) > 1e-6:
                    seg.append(pts)
            if seg:
                tykk = abs(round(z / ek)) % 5 == 0
                ut.append({"z": round(z, 4), "tykk": tykk, "segmenter": seg})
        return ut

    def hoydekurver_prim(self):
        inn = self.hoydekurver_innstilling()
        if not inn["vis"]:
            return []
        prim = []
        for k in self.hoydekurver(inn["ekvidistanse"]):
            for a, b in k["segmenter"]:
                prim.append({"t": "linje", "a": a, "b": b, "lag": "projeksjon", "farge": "#8a6d4b", "w": 0.35 if k["tykk"] else 0.13})
            hel = abs(k["z"] - round(k["z"])) < 1e-6
            if k["tykk"] or hel:
                # kotetallet midt på det stykket av kurven som ligger lengst inn på terrenget (ikke ute ved kanten)
                alle = [q for sg in k["segmenter"] for q in sg]
                cx = sum(q[0] for q in alle) / len(alle)
                cy = sum(q[1] for q in alle) / len(alle)
                a, b = min(k["segmenter"], key=lambda sg: math.dist(((sg[0][0] + sg[1][0]) / 2, (sg[0][1] + sg[1][1]) / 2), (cx, cy)))
                m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
                prim.append({"t": "tekst", "p": m, "tekst": (f"{k['z']:.0f}" if hel else f"{k['z']:.1f}").replace(".", ","), "h": 2.2, "lag": "tekst", "farge": "#8a6d4b"})
        return prim
