"""Innvendig oppriss med markør (som ArchiCADs Interior Elevation): klikk i et rom, og rommet får en markør i planen
med en trekant mot hver vegg. Hver vegg blir en opprisstegning (Innvendig 1 – vegg A, B …) under Oppriss i prosjektkartet.
Rommet finnes fra veggene, så det trengs ikke noe romobjekt. Markøren er en IfcAnnotation og kan flyttes eller slettes."""
import json
import math

import numpy as np
import ifcopenshell.api
import ifcopenshell.util.element as uel

API = ifcopenshell.api.run
PSET = "ViddeArch_Innvendig"


class OpprissMarkor:
    def innvendig_oppriss(self, punkt, etasje_id, navn=None):
        pts = self.finn_rom(punkt, etasje_id)
        if not pts or len(pts) < 3:
            raise ValueError("Klikk inne i et lukket rom (vegger hele veien rundt)")
        e, kote, eh = self._etasje_info(etasje_id)
        nr = len(self.innvendige_oppriss()) + 1

        def fn():
            a = API("root.create_entity", self.f, ifc_class="IfcAnnotation", name=navn or f"Innvendig {nr}")
            a.ObjectType = "ELEVATIONMARKER"
            API("spatial.assign_container", self.f, relating_structure=e, products=[a])
            self._pset(a, PSET, {"Punkter": json.dumps([[round(float(x), 4), round(float(y), 4)] for x, y in pts]),
                                 "Senter": f"{float(punkt[0])},{float(punkt[1])}", "Nummer": str(nr)})
            return {"id": a.GlobalId, "navn": a.Name, "vegger": len(self._markor_kanter(pts))}, {a.GlobalId}
        return self.kjor(fn)

    def innvendige_oppriss(self):
        ut = []
        for a in self.alle("IfcAnnotation"):
            d = uel.get_pset(a, PSET)
            if not d:
                continue
            try:
                pts = json.loads(d.get("Punkter") or "[]")
                c = [float(x) for x in (d.get("Senter") or "0,0").split(",")]
            except Exception:
                continue
            e = uel.get_container(a)
            ut.append({"id": a.GlobalId, "navn": a.Name or "Oppriss", "punkter": pts, "senter": c, "etasje": e.GlobalId if e else None})
        return ut

    @staticmethod
    def _markor_kanter(pts):
        from shapely.geometry import Polygon
        poly = Polygon(pts)
        ring = list(poly.exterior.coords)
        if not poly.exterior.is_ccw:
            ring = ring[::-1]
        ut = []
        for a, b in zip(ring, ring[1:]):
            a, b = np.array(a, float), np.array(b, float)
            L = float(np.linalg.norm(b - a))
            if L < 0.6:
                continue
            u = (b - a) / L
            inn = np.array([-u[1], u[0]])
            D = max(float((np.array(q) - a) @ inn) for q in ring) - 0.05
            ut.append((a, b, u, inn, D))
        return ut

    def markor_oppriss_defs(self):
        ut = []
        for m in self.innvendige_oppriss():
            try:
                _e, kote, H = self._etasje_info(m["etasje"])
            except Exception:
                continue
            for n, (a, b, u, inn, D) in enumerate(self._markor_kanter(m["punkter"])):
                p1, p2 = a + inn * D, b + inn * D
                ut.append({"id": f"oppriss-m-{m['id']}-{n}", "type": "oppriss", "navn": f"{m['navn']} – vegg {chr(65 + n)}",
                           "p1": [float(p2[0]), float(p2[1])], "p2": [float(p1[0]), float(p1[1])], "dybde": D + 0.35,
                           "markor": m["id"], "kote": kote, "hoyde": H})
        return ut

    def _markor_prim(self, skala, etasje=None):
        """Markøren i planen: sirkel med nummeret og en fylt trekant mot hver vegg, med bokstaven ved spissen."""
        mm = float(skala) / 1000.0
        prim = []
        for m in self.innvendige_oppriss():
            if etasje is not None and m["etasje"] != etasje:
                continue
            c = np.array(m["senter"], float)
            r = 4.5 * mm
            el = m["id"]
            prim.append({"t": "sirkel", "p": tuple(c), "r": r, "lag": "snittlinje", "snittmerke": True, "el": el})
            nr = m["navn"].split()[-1] if m["navn"].split() else "1"
            prim.append({"t": "tekst", "p": (float(c[0]), float(c[1] - 1.2 * mm)), "tekst": nr, "h": 3.2, "lag": "tekst", "anker": "midt", "snittmerke": True, "el": el})
            for n, (a, b, u, inn, D) in enumerate(self._markor_kanter(m["punkter"])):
                ut_ = -inn  # synsretningen: mot veggen
                spiss = c + ut_ * r * 1.9
                b1 = c + ut_ * r * 0.72 + u * r * 0.7
                b2 = c + ut_ * r * 0.72 - u * r * 0.7
                prim.append({"t": "flate", "ytre": [tuple(spiss), tuple(b1), tuple(b2), tuple(spiss)], "hull": [], "fyll": "#111111", "lag": "snittlinje", "snittmerke": True, "el": el})
                tp = c + ut_ * r * 2.9 - np.array([0.0, 1.0 * mm])
                prim.append({"t": "tekst", "p": tuple(tp), "tekst": chr(65 + n), "h": 2.5, "lag": "tekst", "anker": "midt", "snittmerke": True, "el": el})
        return prim

    def flytt_markor(self, gid, dx, dy):
        a = self.f.by_guid(gid)
        d = uel.get_pset(a, PSET)
        if not d:
            return None
        pts = [[x + dx, y + dy] for x, y in json.loads(d["Punkter"])]
        c = [float(v) for v in d["Senter"].split(",")]
        self._pset(a, PSET, {"Punkter": json.dumps(pts), "Senter": f"{c[0] + dx},{c[1] + dy}"})
        return gid
