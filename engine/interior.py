# ViddeArch – interiør: overflater per rom (gulv, vegg, himling, lister), mengder av overflatene,
# gulvbelegg og himling som egne deler (IfcCovering), og interiøroppriss av hver vegg i et rom.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import math

import numpy as np
import ifcopenshell.api
import ifcopenshell.util.element as uel
import ifcopenshell.util.placement as upl

API = ifcopenshell.api.run

# overflater: navn -> (tykkelse m, farge)
OVERFLATER = {
    "gulv": {
        "Parkett eik 14": (0.014, (0.80, 0.64, 0.42)), "Parkett ask 14": (0.014, (0.88, 0.80, 0.66)), "Laminat 8": (0.008, (0.72, 0.58, 0.42)),
        "Vinyl 3": (0.003, (0.70, 0.70, 0.68)), "Linoleum 3": (0.003, (0.62, 0.64, 0.60)), "Flis 30 × 60 på membran": (0.015, (0.78, 0.78, 0.76)),
        "Flis 60 × 60": (0.012, (0.74, 0.74, 0.72)), "Teppe": (0.008, (0.55, 0.57, 0.62)), "Betong slipt": (0.0, (0.68, 0.68, 0.66)),
        "Heltre furu 21": (0.021, (0.88, 0.74, 0.52)),
    },
    "vegg": {
        "Malt hvit": (0.0, (0.95, 0.95, 0.93)), "Malt farge": (0.0, (0.80, 0.85, 0.88)), "Tapet": (0.001, (0.92, 0.90, 0.84)),
        "Flis 30 × 60 på membran": (0.012, (0.92, 0.92, 0.95)), "Våtromsplater": (0.010, (0.88, 0.90, 0.92)), "Panel furu": (0.014, (0.88, 0.74, 0.52)),
        "Mikrosement": (0.003, (0.80, 0.78, 0.74)), "Pusset og malt": (0.010, (0.94, 0.93, 0.90)),
    },
    "himling": {
        "Gips malt hvit": (0.0125, (0.97, 0.97, 0.96)), "Himlingsplater 600 × 600": (0.015, (0.96, 0.96, 0.96)), "Panel furu": (0.014, (0.88, 0.74, 0.52)),
        "Malt betong": (0.0, (0.90, 0.90, 0.88)), "Våtromsplater": (0.010, (0.95, 0.95, 0.96)),
    },
    "list": {
        "Gulvlist hvit 12 × 58": (0.058, (0.97, 0.97, 0.97)), "Gulvlist eik 15 × 58": (0.058, (0.80, 0.64, 0.42)), "Flis sokkel": (0.08, (0.78, 0.78, 0.76)), "Ingen": (0.0, (0, 0, 0)),
    },
}


class Interior:
    def overflate_bibliotek(self):
        return {k: list(v.keys()) for k, v in OVERFLATER.items()}

    def _rom_polygon(self, sp):
        from shapely.geometry import Polygon
        from shapely.ops import unary_union
        mh = self._mesh(sp)
        if not mh:
            return None, 0.0, 0.0
        v, f = mh
        A, n, _ = self._mesh_tall(v, f)
        tri = [Polygon(v[t][:, :2]) for t in f[n[:, 2] < -0.9]]
        poly = unary_union([p for p in tri if p.is_valid and p.area > 1e-9])
        poly = poly.buffer(1e-5).buffer(-1e-5)
        return poly, float(v[:, 2].min()), float(v[:, 2].max() - v[:, 2].min())

    def overflater(self, sp):
        d = uel.get_pset(sp, "Pset_SpaceCoveringRequirements") or {}
        return {"gulv": d.get("FloorCovering") or "", "vegg": d.get("WallCovering") or "", "himling": d.get("CeilingCovering") or "",
                "list": d.get("SkirtingBoard") or ""}

    def sett_overflater(self, ids, verdier):
        """verdier: {gulv, vegg, himling, list} – navn fra biblioteket eller egen tekst. Tom tekst fjerner."""
        nokkel = {"gulv": "FloorCovering", "vegg": "WallCovering", "himling": "CeilingCovering", "list": "SkirtingBoard"}

        def fn():
            for gid in ids:
                sp = self.f.by_guid(gid)
                d = uel.get_pset(sp, "Pset_SpaceCoveringRequirements", should_inherit=False)
                ps = self.f.by_id(d["id"]) if d else API("pset.add_pset", self.f, product=sp, name="Pset_SpaceCoveringRequirements")
                API("pset.edit_pset", self.f, pset=ps, properties={nokkel[k]: (v or None) for k, v in verdier.items() if k in nokkel})
            return {"antall": len(ids)}, set()
        return self.kjor(fn)[0]

    def _aapninger_paa_rand(self, poly, kote, hoyde):
        """Dører og vinduer som sitter i veggene rundt rommet: [(art, bredde, høyde, brystning)]."""
        from shapely.geometry import Point
        ut = []
        rand = poly.exterior if hasattr(poly, "exterior") else None
        if rand is None:
            return ut
        for el in list(self.alle("IfcDoor")) + list(self.alle("IfcWindow")):
            m = upl.get_local_placement(el.ObjectPlacement)
            b = self.tilm(el.OverallWidth or 0)
            h = self.tilm(el.OverallHeight or 0)
            x, y, z = m[0][3] * self.skala, m[1][3] * self.skala, m[2][3] * self.skala
            ux, uy = m[0][0], m[1][0]
            midt = Point(x + ux * b / 2, y + uy * b / 2)
            if rand.distance(midt) < 0.35 and kote - 0.1 <= z <= kote + hoyde:
                ut.append(("dør" if el.is_a("IfcDoor") else "vindu", b, h, max(0.0, z - kote)))
        return ut

    def rom_overflater(self, sp):
        """Mengder for rommets overflater, beregnet fra formen og dørene/vinduene i veggene rundt."""
        poly, kote, H = self._rom_polygon(sp)
        if poly is None or poly.is_empty:
            return None
        g = getattr(poly, "geoms", None)
        hoved = max(g, key=lambda p: p.area) if g else poly
        omkrets = float(hoved.exterior.length)
        aap = self._aapninger_paa_rand(hoved, kote, H)
        dorer = sum(b for a, b, h, br in aap if a == "dør")
        aap_areal = sum(b * min(h, H - br) for a, b, h, br in aap)
        return {"gulv": float(poly.area), "himling": float(poly.area), "omkrets": omkrets, "hoyde": H,
                "veggBrutto": omkrets * H, "veggNetto": max(0.0, omkrets * H - aap_areal), "lister": max(0.0, omkrets - dorer),
                "dorer": sum(1 for a, *_ in aap if a == "dør"), "vinduer": sum(1 for a, *_ in aap if a == "vindu")}

    def overflateliste(self):
        rader = []
        for sp in self.alle("IfcSpace"):
            info = self.rom_info(sp)["rom"]
            beh = sp.Decomposes[0].RelatingObject if getattr(sp, "Decomposes", None) else self._beholder(sp)
            rader.append({"id": sp.GlobalId, "nummer": info["nummer"], "navn": info["navn"], "etasje": beh.Name if beh else "",
                          "overflater": self.overflater(sp), "mengde": self.rom_overflater(sp)})
        rader.sort(key=lambda r: (r["etasje"], r["nummer"]))
        return {"rader": rader, "bibliotek": self.overflate_bibliotek()}

    def _fotlist(self, sp, poly, kote, navn, beh):
        """Gulvlist rundt rommet (IfcCovering SKIRTINGBOARD), avbrutt ved dørene. Tykkelse og høyde fra navnet (12 × 58)."""
        import re
        from shapely.geometry import MultiPoint
        P = self.tilp
        h, farge = OVERFLATER["list"].get(navn, (0.058, (0.95, 0.95, 0.95)))
        tykk = 0.012
        m = re.search(r"(\d+)\s*[×x]\s*(\d+)", navn)
        if m:
            tykk, h = int(m.group(1)) / 1000, int(m.group(2)) / 1000
        if h <= 0:
            return None
        ring = poly.difference(poly.buffer(-tykk, join_style=2))
        # dørene: alt innenfor dørbladets fotavtrykk (og litt til) tas bort
        for d in self.alle("IfcDoor"):
            mh = self._mesh(d)
            if not mh:
                continue
            v, f = mh
            if v[:, 2].min() > kote + 0.3 or v[:, 2].max() < kote:
                continue
            fot = MultiPoint([tuple(q) for q in v[:, :2]]).convex_hull.buffer(0.01)
            if fot.intersects(ring):
                ring = ring.difference(fot)
        deler = [g for g in getattr(ring, "geoms", [ring]) if g.area > 1e-6]
        if not deler:
            return None
        sb = self._sb()
        items = []
        for g_ in deler:
            pts = [(P(x), P(y)) for x, y in list(g_.exterior.coords)[:-1]]
            hull = [sb.polyline([(P(x), P(y)) for x, y in list(i_.coords)[:-1]], closed=True) for i_ in g_.interiors]
            items.append(sb.extrude(sb.profile(sb.polyline(pts, closed=True), inner_curves=hull), magnitude=P(h)))  # ringen rundt rommet (med hullet)
        el = API("root.create_entity", self.f, ifc_class="IfcCovering", name=f"Gulvlist – {navn}")
        el.PredefinedType = "SKIRTINGBOARD"
        API("geometry.assign_representation", self.f, product=el, representation=sb.get_representation(self.body, items))
        self._plasser_si(el, np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, kote], [0, 0, 0, 1]], float))
        API("spatial.assign_container", self.f, relating_structure=beh, products=[el])
        self._sett_materiale(el, navn, "finish", farge)
        lengde = sum(g.area for g in deler) / tykk  # løpemeter langs veggen
        self._pset(el, "ViddeArch_Belegg", {"Rom": sp.GlobalId, "Art": "list", "Lengde": round(float(lengde), 3)})
        return el

    def lag_belegg(self, ids, gulv=True, himling=True, lister=True):
        """Lager gulvbelegg, himling og gulvlister som egne deler (IfcCovering) i rommene, med overflaten som materiale."""
        def fn():
            nye = set()
            P = self.tilp
            for gid in ids:
                sp = self.f.by_guid(gid)
                poly, kote, H = self._rom_polygon(sp)
                if poly is None or poly.is_empty:
                    continue
                beh = sp.Decomposes[0].RelatingObject if getattr(sp, "Decomposes", None) else self._beholder(sp)
                o = self.overflater(sp)
                if lister and o["list"] and o["list"] != "Ingen":
                    for el in list(self.alle("IfcCovering")):
                        d = uel.get_pset(el, "ViddeArch_Belegg") or {}
                        if d.get("Rom") == gid and d.get("Art") == "list":
                            API("root.remove_product", self.f, product=el)
                    g = getattr(poly, "geoms", None)
                    hoved = max(g, key=lambda p: p.area) if g else poly
                    # listen står oppå gulvbelegget når det er laget
                    gt = OVERFLATER["gulv"].get(o["gulv"], (0.0, None))[0] if gulv and o["gulv"] else 0.0
                    el = self._fotlist(sp, hoved, kote + max(gt, 0.003 if gulv and o["gulv"] else 0.0), o["list"], beh)
                    if el is not None:
                        nye.add(el.GlobalId)
                for art, z, navn in (("gulv", kote, o["gulv"]), ("himling", kote + H, o["himling"])):
                    if (art == "gulv" and not gulv) or (art == "himling" and not himling) or not navn:
                        continue
                    t, farge = OVERFLATER[art].get(navn, (0.01, (0.85, 0.85, 0.85)))
                    t = max(t, 0.003)
                    # gamle belegg av samme art i rommet fjernes først
                    for el in list(self.alle("IfcCovering")):
                        d = uel.get_pset(el, "ViddeArch_Belegg") or {}
                        if d.get("Rom") == gid and d.get("Art") == art:
                            API("root.remove_product", self.f, product=el)
                    sb = self._sb()
                    items = []
                    for g_ in getattr(poly, "geoms", [poly]):
                        pts = [(P(x), P(y)) for x, y in list(g_.exterior.coords)[:-1]]
                        prof = sb.profile(sb.polyline(pts, closed=True))
                        items.append(sb.extrude(prof, magnitude=P(t), position=(0.0, 0.0, P(0 if art == "gulv" else -t))))
                    el = API("root.create_entity", self.f, ifc_class="IfcCovering", name=f"{'Gulv' if art == 'gulv' else 'Himling'} – {navn}")
                    el.PredefinedType = "FLOORING" if art == "gulv" else "CEILING"
                    API("geometry.assign_representation", self.f, product=el, representation=sb.get_representation(self.body, items))
                    self._plasser_si(el, np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, z], [0, 0, 0, 1]], float))
                    API("spatial.assign_container", self.f, relating_structure=beh, products=[el])
                    self._sett_materiale(el, navn, "finish", farge)
                    self._pset(el, "ViddeArch_Belegg", {"Rom": gid, "Art": art})
                    fa = self.romfarger(sp)[art]["farge"] if hasattr(self, "romfarger") else ""
                    if fa:
                        self._farge_paa(el, fa)
                    nye.add(el.GlobalId)
            return {"nye": sorted(nye)}, nye
        return self.kjor(fn)

    # ---------- interiøroppriss ----------
    def oppriss_defs(self):
        """Én tegning per vegg i hvert rom: linjen ligger rett innenfor veggen og ser mot den."""
        ut = []
        for sp in self.alle("IfcSpace"):
            poly, kote, H = self._rom_polygon(sp)
            if poly is None or poly.is_empty:
                continue
            g = getattr(poly, "geoms", None)
            hoved = max(g, key=lambda p: p.area) if g else poly
            ring = list(hoved.exterior.coords)
            # mot klokka, så venstre side av hver kant er utenfor rommet (mot veggen)
            if hoved.exterior.is_ccw is False:
                ring = ring[::-1]
            info = self.rom_info(sp)["rom"]
            n = 0
            for a, b in zip(ring, ring[1:]):
                a, b = np.array(a), np.array(b)
                L = float(np.linalg.norm(b - a))
                if L < 0.6:
                    continue
                u = (b - a) / L
                inn = np.array([-u[1], u[0]])  # venstre for kanten = inn i rommet når ringen går mot klokka
                # linjen legges ved motsatt side av rommet, så alt foran veggen kommer med
                D = max(float((np.array(q) - a) @ inn) for q in ring) - 0.05
                p1 = a + inn * D
                p2 = b + inn * D
                # tegn_vertikal ser mot venstre side av linjen p1→p2: snu linjen så den ser mot veggen
                navn = f"Oppriss {info['nummer']} {info['navn']} – vegg {chr(65 + n)}".replace("  ", " ")
                ut.append({"id": f"oppriss-{sp.GlobalId}-{n}", "type": "oppriss", "navn": navn, "p1": [float(p2[0]), float(p2[1])], "p2": [float(p1[0]), float(p1[1])],
                           "dybde": D + 0.35, "rom": sp.GlobalId})
                n += 1
        return ut
