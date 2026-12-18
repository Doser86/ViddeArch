# ViddeArch – gulv oppå dekker: gulvbelegg (parkett, flis, belegg …) lagt på toppen av ett eller flere dekker, mellom
# veggene som står på dekket. Eget element (IfcCovering FLOORING) med areal i mengdene; følger dekket når det endres.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import numpy as np
import ifcopenshell.api
import ifcopenshell.util.element as uel

API = ifcopenshell.api.run
PSET = "ViddeArch_GulvPaaDekke"


class GulvPaaDekke:
    def gulvtyper(self):
        from interior import OVERFLATER
        return [{"navn": k, "tykkelse": v[0]} for k, v in OVERFLATER["gulv"].items()]

    def _dekke_topp(self, dekke):
        """(polygon, z) for toppflaten av dekket, ut fra formen."""
        from shapely.geometry import Polygon
        from shapely.ops import unary_union
        mh = self._mesh(dekke)
        if not mh:
            return None, None
        v, f = mh
        z = float(v[:, 2].max())
        biter = []
        for t in f:
            p = v[t]
            n = np.cross(p[1] - p[0], p[2] - p[0])
            L = np.linalg.norm(n)
            if L < 1e-12 or n[2] / L < 0.99 or abs(float(p[:, 2].mean()) - z) > 0.003:
                continue
            biter.append(Polygon(p[:, :2]))
        if not biter:
            return None, None
        return unary_union(biter).buffer(1e-4).buffer(-1e-4), z

    def gulv_paa_dekke(self, ids, gulv="Parkett eik 14", mellom_vegger=True):
        from interior import OVERFLATER
        if gulv not in OVERFLATER["gulv"]:
            raise ValueError("Ukjent gulvtype")
        t, farge = OVERFLATER["gulv"][gulv]
        t = max(float(t), 0.003)
        dekker = [self.f.by_guid(g) for g in ids]
        dekker = [d for d in dekker if d.is_a("IfcSlab")]
        if not dekker:
            raise ValueError("Velg ett eller flere dekker")
        P = self.tilp

        def fn():
            berort = set()
            for d in dekker:
                for el in list(self.f.by_type("IfcCovering")):
                    if (uel.get_pset(el, PSET) or {}).get("Dekke") == d.GlobalId:
                        berort.add(el.GlobalId)
                        API("root.remove_product", self.f, product=el)
                poly, z = self._dekke_topp(d)
                if poly is None or poly.is_empty:
                    continue
                if mellom_vegger:
                    vegger = []
                    for w in self.f.by_type("IfcWall"):
                        a = self._vegg_akse(w)
                        if not a or abs(float(a[0][2]) - z) > 0.08:
                            continue
                        fp = self._fotavtrykk_vegg(w) if hasattr(self, "_fotavtrykk_vegg") else None
                        if fp is not None:
                            vegger.append(fp)
                    if vegger:
                        from shapely.ops import unary_union
                        poly = poly.difference(unary_union(vegger).buffer(0.001))
                biter = [g for g in getattr(poly, "geoms", [poly]) if g.area > 0.05]
                if not biter:
                    continue
                sb = self._sb()
                items = []
                for g_ in biter:
                    ytre = [(P(x), P(y)) for x, y in list(g_.exterior.coords)[:-1]]
                    hull = [sb.polyline([(P(x), P(y)) for x, y in list(r.coords)[:-1]], closed=True) for r in g_.interiors]
                    prof = sb.profile(sb.polyline(ytre, closed=True), inner_curves=hull) if hull else sb.profile(sb.polyline(ytre, closed=True))
                    items.append(sb.extrude(prof, magnitude=P(t), position=(0.0, 0.0, 0.0)))
                el = API("root.create_entity", self.f, ifc_class="IfcCovering", name=f"Gulv – {gulv}")
                el.PredefinedType = "FLOORING"
                API("geometry.assign_representation", self.f, product=el, representation=sb.get_representation(self.body, items))
                self._plasser_si(el, np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, z], [0, 0, 0, 1]], float))
                beh = self._beholder(d)
                if beh:
                    API("spatial.assign_container", self.f, relating_structure=beh, products=[el])
                self._sett_materiale(el, gulv, "finish", farge)
                areal = float(sum(g.area for g in biter))
                self._pset(el, PSET, {"Dekke": d.GlobalId, "Gulv": gulv, "Areal": round(areal, 2), "MellomVegger": bool(mellom_vegger)})
                self._pset(el, "Qto_CoveringBaseQuantities", {"NetArea": round(areal, 3), "Width": t})
                berort |= {el.GlobalId, d.GlobalId}
            if not berort:
                raise ValueError("Fant ingen toppflate på dekket")
            return {"antall": len(dekker)}, berort
        return self.kjor(fn)

    def gulv_data(self, dekke):
        for el in self.f.by_type("IfcCovering"):
            d = uel.get_pset(el, PSET) or {}
            if d.get("Dekke") == dekke.GlobalId:
                return {"gulv": d.get("Gulv"), "areal": d.get("Areal"), "id": el.GlobalId}
        return None

    def oppdater_gulv(self, berort):
        """Gulvet legges på nytt når dekket eller veggene på det endres, og fjernes med dekket."""
        ut = set()
        if not berort:
            return ut
        b = set(berort)
        gulv = [(el, uel.get_pset(el, PSET) or {}) for el in self.f.by_type("IfcCovering") if (uel.get_pset(el, PSET) or {}).get("Dekke")]
        if not gulv:
            return ut
        vegg_endret = any(self._er_vegg(g) for g in b)
        for el, d in gulv:
            try:
                dk = self.f.by_guid(d["Dekke"])
            except RuntimeError:
                ut.add(el.GlobalId)
                API("root.remove_product", self.f, product=el)
                continue
            if dk.GlobalId in b or vegg_endret:
                if el.GlobalId in b:
                    continue
                r = self.gulv_paa_dekke([dk.GlobalId], d.get("Gulv") or "Parkett eik 14", bool(d.get("MellomVegger", True)))
                ut |= set(r[1]) if isinstance(r, tuple) else set()
        return ut

    def _er_vegg(self, g):
        try:
            return self.f.by_guid(g).is_a("IfcWall")
        except RuntimeError:
            return True  # slettet del – kan ha vært en vegg
