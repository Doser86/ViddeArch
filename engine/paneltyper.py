# ViddeArch – paneltyper for utvendig kledning: stående og liggende dobbeltfals, skyggepanel, lektepanel og
# tømmermannskledning. Profilen bygges i 3D som et eget kledningselement (IfcCovering CLADDING) utenpå veggen,
# skåret rundt dører og vinduer, og gir mengder (kledd areal, løpemeter bord og lekter).
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import numpy as np
import ifcopenshell.api
import ifcopenshell.util.element as uel
import ifcopenshell.util.placement as upl

API = ifcopenshell.api.run
PSET = "ViddeArch_Kledning"

# Profilene er relieffet foran veggflaten, sett i snitt: u = på tvers av bordet (mm, fra bordets ene kant),
# d = ut fra veggflaten (mm). cc = avstanden mellom bordene (dekkbredde). lekt = egne lekter over skjøtene.
PANELTYPER = {
    "liggende_dobbeltfals": {"navn": "Liggende dobbeltfals 19 × 148", "retning": "liggende", "cc": 128, "bord": "19 × 148",
                             "deler": [[(0, 0), (128, 0), (128, 3), (124, 6), (4, 6), (0, 3)]]},
    "staende_dobbeltfals": {"navn": "Stående dobbeltfals 19 × 148", "retning": "staende", "cc": 128, "bord": "19 × 148",
                            "deler": [[(0, 0), (128, 0), (128, 3), (124, 6), (4, 6), (0, 3)]]},
    "skyggepanel": {"navn": "Liggende skyggepanel 19 × 148", "retning": "liggende", "cc": 134, "bord": "19 × 148",
                    "deler": [[(10, 0), (134, 0), (134, 7), (10, 7)]]},
    "staende_skyggepanel": {"navn": "Stående skyggepanel 19 × 148", "retning": "staende", "cc": 134, "bord": "19 × 148",
                            "deler": [[(10, 0), (134, 0), (134, 7), (10, 7)]]},
    "lektepanel": {"navn": "Lektepanel 19 × 148 + lekt 23 × 48", "retning": "staende", "cc": 160, "bord": "19 × 148", "lekt": "23 × 48",
                   "deler": [[(1, 0), (159, 0), (159, 2), (1, 2)], [(-24, 0), (24, 0), (24, 23), (-24, 23)]]},
    "tommermannskledning": {"navn": "Tømmermannskledning 19 × 148 + 19 × 98", "retning": "staende", "cc": 198, "bord": "19 × 148", "lekt": "19 × 98",
                            "deler": [[(1, 0), (147, 0), (147, 2), (1, 2)], [(148 - 24, 2), (148 + 74, 2), (148 + 74, 21), (148 - 24, 21)]]},
    "liggende_faspanel": {"navn": "Liggende faspanel 19 × 123", "retning": "liggende", "cc": 110, "bord": "19 × 123",
                          "deler": [[(0, 0), (110, 0), (110, 5), (106, 7), (6, 7), (0, 2)]]},
}


class Paneltyper:
    def paneltyper(self):
        return [{"id": k, "navn": v["navn"], "retning": v["retning"], "cc": v["cc"] / 1000, "bord": v["bord"], "lekt": v.get("lekt")}
                for k, v in PANELTYPER.items()]

    def _kledning_for(self, g):
        return [c for c in self.f.by_type("IfcCovering") if (uel.get_pset(c, PSET) or {}).get("Vegg") == g]

    def kledning_data(self, w):
        d = uel.get_pset(w, PSET) or {}
        if not d.get("Type"):
            return None
        return {"type": d["Type"], "navn": PANELTYPER.get(d["Type"], {}).get("navn", d["Type"])}

    def sett_paneltype(self, ids, type_id):
        """Gir veggene en paneltype (tom = vanlig flat kledning). Profilen bygges som eget kledningselement."""
        if type_id and type_id not in PANELTYPER:
            raise ValueError("Ukjent paneltype")
        vegger = [self.f.by_guid(g) for g in ids]
        vegger = [w for w in vegger if w.is_a("IfcWall")]
        if not vegger:
            raise ValueError("Velg en eller flere vegger")

        def fn():
            berort = set()
            for w in vegger:
                self._pset(w, PSET, {"Type": type_id or ""})
                berort |= self._bygg_kledning(w)
            return {"antall": len(vegger)}, berort
        return self.kjor(fn)

    def _bygg_kledning(self, w):
        berort = {w.GlobalId}
        for c in self._kledning_for(w.GlobalId):
            berort.add(c.GlobalId)
            API("root.remove_product", self.f, product=c)
        typ = PANELTYPER.get((uel.get_pset(w, PSET) or {}).get("Type") or "")
        if not typ:
            return berort
        a = self._vegg_akse(w)
        if not a:
            return berort
        L = float(a[2])
        H = float(self._vegg_hoyde(w))
        y0 = float(self._vegg_y0(w))
        P = self.tilp
        cc = typ["cc"] / 1000.0
        staende = typ["retning"] == "staende"
        # dører og vinduer i veggflaten (langs, nederst, øverst)
        hull = []
        for _el, s0, s1 in self._aapninger_i_vegg(w):
            try:
                _v, _m, _b, h, br = self._aapning_data(_el)
            except Exception:
                continue
            hull.append((s0, s1, br, br + h))
        langs_L, tvers_L = (H, L) if staende else (L, H)

        def fri(t0, t1):
            """Intervallene langs bordet som ikke er dekket av en åpning, for bordet som ligger fra t0 til t1 på tvers."""
            ut = [(0.0, langs_L)]
            for s0, s1, z0, z1 in hull:
                a0, a1, b0, b1 = (z0, z1, s0, s1) if staende else (s0, s1, z0, z1)
                if b1 <= t0 + 1e-6 or b0 >= t1 - 1e-6:
                    continue
                ny = []
                for x0, x1 in ut:
                    if a1 <= x0 or a0 >= x1:
                        ny.append((x0, x1))
                        continue
                    if a0 > x0 + 0.005:
                        ny.append((x0, a0))
                    if a1 < x1 - 0.005:
                        ny.append((a1, x1))
                ut = ny
            return ut

        from shapely.geometry import Polygon, box as sbox

        def lag_prof(pts):
            cp = [self.f.createIfcCartesianPoint([P(x), P(y)]) for x, y in pts]
            return self.f.createIfcArbitraryClosedProfileDef("AREA", None, self.f.createIfcPolyline(cp + [cp[0]]))

        profiler = []
        for del_ in typ["deler"]:
            pts = [(u / 1000.0, (-d if staende else d) / 1000.0) for u, d in del_]
            profiler.append((min(u for u, _d in del_) / 1000.0, max(u for u, _d in del_) / 1000.0, lag_prof(pts), Polygon(pts)))

        def klippet(poly, lo, hi):
            """Profilen kuttet ved veggens ender/topp (lo..hi på tvers, i bordets egne mål)."""
            q = poly.intersection(sbox(lo, -1.0, hi, 1.0))
            if q.is_empty or q.area < 1e-8 or q.geom_type != "Polygon":
                return None
            return lag_prof(list(q.exterior.coords)[:-1])
        dz = self.f.createIfcDirection([0.0, 0.0, 1.0])
        if staende:
            akse, ref = self.f.createIfcDirection([0.0, 0.0, 1.0]), self.f.createIfcDirection([1.0, 0.0, 0.0])
        else:
            akse, ref = self.f.createIfcDirection([1.0, 0.0, 0.0]), self.f.createIfcDirection([0.0, 0.0, 1.0])
        items = []
        lm_bord = lm_lekt = 0.0
        n = int(np.ceil(tvers_L / cc - 1e-6))
        for k in range(n):
            base = k * cc
            for i, (umin, umax, prof, poly) in enumerate(profiler):
                t0, t1 = max(0.0, base + umin), min(tvers_L, base + umax)
                if t1 - t0 < 0.004:
                    continue
                if base + umin < -1e-6 or base + umax > tvers_L + 1e-6:
                    prof = klippet(poly, -base, tvers_L - base)
                    if prof is None:
                        continue
                for x0, x1 in fri(t0, t1):
                    if x1 - x0 < 0.01:
                        continue
                    if staende:
                        loc = [P(base), P(y0), P(x0)]
                    else:
                        loc = [P(x0), P(y0), P(base)]
                    pos = self.f.createIfcAxis2Placement3D(self.f.createIfcCartesianPoint(loc), akse, ref)
                    items.append(self.f.createIfcExtrudedAreaSolid(prof, pos, dz, P(x1 - x0)))
                    if i == 0:
                        lm_bord += x1 - x0
                    else:
                        lm_lekt += x1 - x0
        if not items:
            return berort
        brutto = L * H
        netto = brutto - sum((s1 - s0) * (z1 - z0) for s0, s1, z0, z1 in hull)
        c = API("root.create_entity", self.f, ifc_class="IfcCovering", name=typ["navn"])
        c.PredefinedType = "CLADDING"
        f = lambda x: f"{x:.1f}".replace(".", ",")
        c.ObjectType = f"Bord {typ['bord']}: {f(lm_bord)} lm" + (f" · lekt {typ['lekt']}: {f(lm_lekt)} lm" if typ.get("lekt") else "")
        API("geometry.assign_representation", self.f, product=c, representation=self.f.createIfcShapeRepresentation(self.body, "Body", "SweptSolid", items))
        API("geometry.edit_object_placement", self.f, product=c, matrix=upl.get_local_placement(w.ObjectPlacement), is_si=False)
        beh = self._beholder(w)
        if beh:
            API("spatial.assign_container", self.f, relating_structure=beh, products=[c])
        self._sett_materiale(c, "Kledning tre", "wood", (0.80, 0.68, 0.50))
        self._pset(c, PSET, {"Vegg": w.GlobalId, "Type": [k for k, v in PANELTYPER.items() if v is typ][0], "Areal": round(netto, 2),
                             "LmBord": round(lm_bord, 1), "LmLekt": round(lm_lekt, 1), "Bord": typ["bord"], "Lekt": typ.get("lekt") or ""})
        self._pset(c, "Qto_CoveringBaseQuantities", {"NetArea": round(netto, 3), "GrossArea": round(brutto, 3)})
        berort.add(c.GlobalId)
        return berort

    def oppdater_kledning(self, berort):
        """Kledningen bygges på nytt når veggen eller dørene/vinduene i den er endret, og fjernes med veggen."""
        ut = set()
        if not berort:
            return ut
        bset = set(berort)
        for c in list(self.f.by_type("IfcCovering")):
            g = (uel.get_pset(c, PSET) or {}).get("Vegg")
            if not g:
                continue
            try:
                self.f.by_guid(g)
            except RuntimeError:
                ut.add(c.GlobalId)
                API("root.remove_product", self.f, product=c)
        for g in bset:
            try:
                w = self.f.by_guid(g)
            except RuntimeError:
                continue
            if w.is_a("IfcWall") and (uel.get_pset(w, PSET) or {}).get("Type"):
                try:
                    ut |= self._bygg_kledning(w)
                except Exception:
                    pass
        return ut
