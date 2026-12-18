# ViddeArch – vegger og dekker skal ikke gå inn i hverandre (ellers telles volumet dobbelt i kalkylen og IFC-modellen
# får kollisjoner). Når et dekke ligger over en vegg, stopper veggen under dekket – som når veggens topp i ArchiCAD
# er knyttet til etasjen over med dekketykkelsen trukket fra.
import numpy as np
import ifcopenshell.util.placement as upl
import ifcopenshell.util.element as uel


class Skjoter:
    def _dekke_info(self, s):
        """(underkant, overkant, omriss) for et dekke i meter, eller None."""
        info = self._omriss_info(s) if hasattr(self, "_omriss_info") else None
        if info is None:
            return None
        from shapely.geometry import Polygon
        solid, M, verden = info
        z0 = float(M[2][3]) * self.skala
        d = float(solid.Depth) * self.skala
        return z0, z0 + d, Polygon(verden)

    def _vegg_fot(self, w):
        a = self._vegg_akse(w)
        if not a:
            return None
        from shapely.geometry import LineString
        t = a[3] or 0.2
        y0 = self._vegg_y0(w) if hasattr(self, "_vegg_y0") else -t / 2
        # veggens fotavtrykk: aksen forskjøvet med lagbruken
        p0, p1 = np.array(a[0][:2], float), np.array(a[1][:2], float)
        d = p1 - p0
        L = float(np.linalg.norm(d))
        if L < 1e-6:
            return None
        u = d / L
        n = np.array([-u[1], u[0]])
        from shapely.geometry import Polygon
        q = [p0 + n * y0, p1 + n * y0, p1 + n * (y0 + t), p0 + n * (y0 + t)]
        return Polygon([tuple(x) for x in q])

    def _vegg_z(self, w):
        m = upl.get_local_placement(w.ObjectPlacement)
        base = float(m[2][3]) * self.skala
        H = self._vegg_hoyde(w) or 0.0
        return base, base + H

    def tilpass_vegger_til_dekker(self, vegger=None, dekker=None):
        """Senker veggtoppen til underkant dekke der et dekke ligger over veggen og veggen ellers ville gått inn i dekket.
        Returnerer settet med endrede vegger."""
        vegger = list(vegger) if vegger is not None else list(self.f.by_type("IfcWall"))
        dekker = list(dekker) if dekker is not None else [s for s in self.f.by_type("IfcSlab") if getattr(s, "PredefinedType", "") != "ROOF"]
        dinfo = [(s, self._dekke_info(s)) for s in dekker]
        dinfo = [(s, i) for s, i in dinfo if i is not None]
        endret = set()
        for w in vegger:
            try:
                fot = self._vegg_fot(w)
                base, topp = self._vegg_z(w)
            except Exception:
                continue
            if fot is None or topp - base < 0.1:
                continue
            ny_topp = None
            for s, (zb, zt, poly) in dinfo:
                # dekket ligger over veggfoten og veggen stikker inn i det (toppen mellom underkant og overkant + 1 mm)
                if zb > base + 0.1 and zb < topp - 1e-4 and topp <= zt + 1e-3:
                    try:
                        overlapp = fot.intersection(poly).area
                    except Exception:
                        overlapp = 0.0
                    if overlapp > 0.25 * fot.area:
                        ny_topp = zb if ny_topp is None else min(ny_topp, zb)
            if ny_topp is not None and ny_topp - base > 0.1:
                self.sett_vegghoyde(w.GlobalId, ny_topp - base)
                endret.add(w.GlobalId)
        return endret


class Trappehull:
    def _trapp_gjennom_dekker(self):
        """[(trapp, dekke, hullomriss)] for trapper som går gjennom et dekke uten hull."""
        from shapely.geometry import MultiPoint
        ut = []
        for tr in self.f.by_type("IfcStair"):
            mh = self._mesh(tr)
            if not mh:
                continue
            v = mh[0]
            z0, z1 = float(v[:, 2].min()), float(v[:, 2].max())
            fot = MultiPoint([tuple(p) for p in v[:, :2]]).convex_hull
            if fot.geom_type != "Polygon":
                continue
            for s in self.f.by_type("IfcSlab"):
                i = self._dekke_info(s)
                if i is None:
                    continue
                zb, zt, poly = i
                if not (z0 < zb - 0.05 and z1 > zb + 0.02):
                    continue
                over = fot.intersection(poly)
                if over.is_empty or over.area < 0.05:
                    continue
                # finnes det allerede et hull her?
                hull = [rel.RelatedOpeningElement for rel in getattr(s, "HasOpenings", []) or []]
                dekket = 0.0
                for h in hull:
                    hm = self._mesh(h)
                    if hm:
                        dekket += MultiPoint([tuple(p) for p in hm[0][:, :2]]).convex_hull.intersection(over).area
                if dekket < 0.8 * over.area:
                    ut.append((tr, s, fot.buffer(0.05, join_style=2)))
        return ut

    def trappehull(self, trapp_id=None):
        """Lager hull i dekket over trappen (trappens fotavtrykk + 50 mm)."""
        funn = [x for x in self._trapp_gjennom_dekker() if trapp_id is None or x[0].GlobalId == trapp_id]
        if not funn:
            raise ValueError("Fant ingen trapp som går gjennom et dekke uten hull")

        def fn():
            berort = set()
            for tr, s, omr in funn:
                e = uel.get_container(s)
                res, b = self.hull([list(p) for p in list(omr.exterior.coords)[:-1]], e.GlobalId)
                berort |= set(b)
            return {"antall": len(funn)}, berort
        return self.kjor(fn)


class DekkeKant:
    def _vegger_ved_dekke(self, s):
        i = self._dekke_info(s)
        if i is None:
            return [], None
        zb, zt, poly = i
        ut = []
        for w in self.f.by_type("IfcWall"):
            try:
                fot = self._vegg_fot(w)
                base, topp = self._vegg_z(w)
            except Exception:
                continue
            if fot is None:
                continue
            if (abs(topp - zb) < 0.06 or abs(base - zt) < 0.06 or (base < zt and topp > zb)) and fot.intersects(poly):
                ut.append((w, fot))
        return ut, poly

    def trekk_inn_dekke(self, gid, til="innside"):
        """Trekker dekkekanten inn fra fasaden: «innside» = til innsiden av veggene (dekket ligger mellom veggene)."""
        from shapely.ops import unary_union
        s = self.f.by_guid(gid)
        vegger, poly = self._vegger_ved_dekke(s)
        if poly is None:
            raise ValueError("Formen til denne delen kan ikke endres med hjørnehåndtak")
        if not vegger:
            raise ValueError("Fant ingen vegger rundt dekket")
        rest = poly.difference(unary_union([f for _w, f in vegger]).buffer(1e-4, join_style=2)).buffer(0)
        biter = [g for g in getattr(rest, "geoms", [rest]) if g.geom_type == "Polygon" and g.area > 0.5]
        if not biter:
            raise ValueError("Dekket ligger helt under veggene")
        storst = max(biter, key=lambda g: g.area).simplify(0.002)

        def fn():
            res, berort = self.endre_omriss(gid, [list(p) for p in list(storst.exterior.coords)[:-1]])
            # veggene under fikk toppen senket til underkant dekke; nå som dekket ligger innenfor, går de opp til etasjen over igjen
            hoyde = {x["id"]: x["hoyde"] for x in self.etasjer()}
            for w, _f in vegger:
                d = uel.get_pset(w, "ViddeArch_Topp") or {}
                beh = self._beholder(w)
                if d.get("TilEtasjenOver") and beh is not None and beh.GlobalId in hoyde:
                    self.sett_vegghoyde(w.GlobalId, hoyde[beh.GlobalId])
                    berort = set(berort) | {w.GlobalId}
            berort = set(berort) | self.tilpass_vegger_til_dekker([w for w, _f in vegger])
            return res, berort
        return self.kjor(fn)

    def dekker_i_fasaden(self):
        """Dekker som går ut i fasadeveggene (synes som et bånd utvendig): [(dekke-id)]."""
        ut = []
        for s in self.f.by_type("IfcSlab"):
            if getattr(s, "PredefinedType", "") in ("ROOF", "BASESLAB"):
                continue
            vegger, poly = self._vegger_ved_dekke(s)
            for w, fot in vegger:
                ute = (uel.get_pset(w, "Pset_WallCommon") or {}).get("IsExternal")
                if ute is None:
                    t = uel.get_type(w)
                    ute = bool(t and "ytter" in (t.Name or "").lower())
                if ute and fot.intersection(poly).area > 0.6 * fot.area:
                    ut.append(s.GlobalId)
                    break
        return ut
