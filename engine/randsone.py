# ViddeArch – randsone på plate på mark: L-elementer av EPS langs kanten av dekket (forskaling som blir stående og
# isolerer randsonen), med valgt høyde, tykkelse og fot inn under platen. Følger dekket når det endres, og gir løpemeter.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import numpy as np
import ifcopenshell.api
import ifcopenshell.util.element as uel

API = ifcopenshell.api.run
PSET = "ViddeArch_Randsone"


class Randsone:
    def _randsone_for(self, dekke_guid):
        return [el for el in self.f.by_type("IfcCovering") if (uel.get_pset(el, PSET) or {}).get("Dekke") == dekke_guid]

    def randsone_data(self, dekke):
        el = self._randsone_for(dekke.GlobalId)
        if not el:
            return None
        d = uel.get_pset(el[0], PSET) or {}
        return {"hoyde": float(d.get("Hoyde", 0.4)), "tykkelse": float(d.get("Tykkelse", 0.1)), "fot": float(d.get("Fot", 0.5)),
                "lengde": d.get("Lengde"), "id": el[0].GlobalId}

    def l_elementer(self, dekke_id, hoyde=0.4, tykkelse=0.1, fot=0.5):
        """L-elementer langs ytterkanten av dekket: loddrett vange utenfor kanten (topp i flukt med dekket) og fot inn under platen."""
        dk = self.f.by_guid(dekke_id)
        if not dk.is_a("IfcSlab"):
            raise ValueError("Velg et dekke (plate på mark)")
        hoyde, tykkelse, fot = float(hoyde), float(tykkelse), float(fot)
        if not (0.2 <= hoyde <= 1.2):
            raise ValueError("L-elementet må være mellom 200 og 1200 mm høyt")
        if not (0.05 <= tykkelse <= 0.3):
            raise ValueError("L-elementet må være mellom 50 og 300 mm tykt")
        if not (0.0 <= fot <= 1.2):
            raise ValueError("Foten må være mellom 0 og 1200 mm")
        poly, z = self._dekke_topp(dk)
        if poly is None or poly.is_empty:
            raise ValueError("Fant ingen toppflate på dekket")
        from shapely.geometry.polygon import orient
        P = self.tilp
        # profilen sett langs kanten: s = utover fra kanten, y = nedover (lokal y peker ned, se under)
        pts = [(0.0, 0.0), (tykkelse, 0.0), (tykkelse, hoyde), (-fot, hoyde), (-fot, hoyde - tykkelse), (0.0, hoyde - tykkelse)] if fot > 0 else \
            [(0.0, 0.0), (tykkelse, 0.0), (tykkelse, hoyde), (0.0, hoyde)]
        cp = [self.f.createIfcCartesianPoint([P(a), P(b)]) for a, b in pts]
        prof = self.f.createIfcArbitraryClosedProfileDef("AREA", None, self.f.createIfcPolyline(cp + [cp[0]]))

        def fn():
            berort = {dk.GlobalId}
            for el in self._randsone_for(dk.GlobalId):
                berort.add(el.GlobalId)
                API("root.remove_product", self.f, product=el)
            items, lm = [], 0.0
            for g_ in getattr(poly, "geoms", [poly]):
                ring = list(orient(g_, 1.0).exterior.coords)
                for (x1, y1), (x2, y2) in zip(ring, ring[1:]):
                    e = np.array([x2 - x1, y2 - y1])
                    L = float(np.linalg.norm(e))
                    if L < 0.02:
                        continue
                    u = e / L
                    n = np.array([u[1], -u[0]])  # utover for en ring mot klokka
                    a = np.array([x1, y1]) - u * tykkelse  # forlenget i hjørnene så vangene møtes
                    pos = self.f.createIfcAxis2Placement3D(self.f.createIfcCartesianPoint([P(float(a[0])), P(float(a[1])), P(z)]),
                                                           self.f.createIfcDirection([float(u[0]), float(u[1]), 0.0]),
                                                           self.f.createIfcDirection([float(n[0]), float(n[1]), 0.0]))
                    items.append(self.f.createIfcExtrudedAreaSolid(prof, pos, self.f.createIfcDirection([0.0, 0.0, 1.0]), P(L + 2 * tykkelse)))
                    lm += L
            if not items:
                raise ValueError("Dekket har ingen kanter å sette L-elementer på")
            el = API("root.create_entity", self.f, ifc_class="IfcCovering", name=f"L-element EPS {round(hoyde * 1000)}")
            el.PredefinedType = "INSULATION"
            API("geometry.assign_representation", self.f, product=el, representation=self.f.createIfcShapeRepresentation(self.body, "Body", "SweptSolid", items))
            API("geometry.edit_object_placement", self.f, product=el, matrix=np.eye(4), is_si=False)
            beh = self._beholder(dk)
            if beh:
                API("spatial.assign_container", self.f, relating_structure=beh, products=[el])
            self._sett_materiale(el, "EPS L-element", "insulation", (0.93, 0.93, 0.9))
            self._pset(el, PSET, {"Dekke": dk.GlobalId, "Hoyde": hoyde, "Tykkelse": tykkelse, "Fot": fot, "Lengde": round(lm, 2)})
            berort.add(el.GlobalId)
            return {"id": el.GlobalId, "lengde": round(lm, 2)}, berort
        return self.kjor(fn)

    def fjern_l_elementer(self, dekke_id):
        dk = self.f.by_guid(dekke_id)

        def fn():
            b = []
            for el in self._randsone_for(dk.GlobalId):
                b.append(el.GlobalId)
                API("root.remove_product", self.f, product=el)
            if not b:
                raise ValueError("Dekket har ingen L-elementer")
            return {"fjernet": len(b)}, set(b) | {dk.GlobalId}
        return self.kjor(fn)

    def oppdater_randsone(self, berort):
        ut = set()
        for el in list(self.f.by_type("IfcCovering")):
            d = uel.get_pset(el, PSET) or {}
            g = d.get("Dekke")
            if not g:
                continue
            try:
                self.f.by_guid(g)
            except RuntimeError:
                ut.add(el.GlobalId)
                API("root.remove_product", self.f, product=el)
                continue
            if g in (berort or ()) and el.GlobalId not in berort:
                try:
                    r = self.l_elementer(g, d.get("Hoyde", 0.4), d.get("Tykkelse", 0.1), d.get("Fot", 0.5))
                    ut |= set(r[1]) if isinstance(r, tuple) else set()
                except Exception:
                    pass
        return ut
