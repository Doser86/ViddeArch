# ViddeArch – hjørne- og kantredigering av flater (dekke, rom, himling, flate tak, sonegrense m.fl.), som ArchiCADs
# «pet palette»: flytt et hjørne, sett inn et hjørne midt på en kant, fjern et hjørne, forskyv en kant.
# Omrisset leses fra og skrives til profilet i IfcExtrudedAreaSolid, så IFC-fila får den nye formen direkte.
import math
import numpy as np
import ifcopenshell.api
import ifcopenshell.util.placement as upl
import ifcopenshell.util.element as uel

API = ifcopenshell.api.run
KLASSER = ("IfcSlab", "IfcSpace", "IfcCovering", "IfcRoof", "IfcFooting", "IfcBuildingElementProxy", "IfcOpeningElement")


class Omriss:
    def _omriss_info(self, el):
        if not el.is_a() in KLASSER:
            return None
        if el.is_a("IfcOpeningElement"):
            # bare vannrette hull i dekker og tak (dør- og vindusåpninger styres av døren/vinduet)
            vert = [r.RelatingBuildingElement for r in getattr(el, "VoidsElements", []) or []]
            if not vert or not (vert[0].is_a("IfcSlab") or vert[0].is_a("IfcRoof")) or getattr(el, "HasFillings", None):
                return None
        rep = getattr(el, "Representation", None)
        if rep is None or not getattr(el, "ObjectPlacement", None):
            return None
        body = [r for r in rep.Representations if r.RepresentationIdentifier == "Body"]
        if len(body) != 1 or len(body[0].Items) != 1:
            return None
        solid = body[0].Items[0]
        if not solid.is_a("IfcExtrudedAreaSolid"):
            return None
        d = solid.ExtrudedDirection.DirectionRatios
        if abs(d[0]) > 1e-6 or abs(d[1]) > 1e-6:
            return None
        prof = solid.SweptArea
        if not prof.is_a("IfcArbitraryClosedProfileDef") or prof.is_a("IfcArbitraryProfileDefWithVoids"):
            return None
        kurve = prof.OuterCurve
        if kurve.is_a("IfcPolyline"):
            lok = [tuple(p.Coordinates[:2]) for p in kurve.Points]
        elif kurve.is_a("IfcIndexedPolyCurve"):
            cl = kurve.Points.CoordList
            if not kurve.Segments:
                lok = [tuple(p[:2]) for p in cl]
            elif all(sg.is_a("IfcLineIndex") for sg in kurve.Segments):
                idx = []
                for sg in kurve.Segments:
                    for k in sg.wrappedValue:
                        if not idx or idx[-1] != k:
                            idx.append(k)
                lok = [tuple(cl[k - 1][:2]) for k in idx]
            else:
                return None  # buede kanter redigeres ikke med hjørnehåndtak ennå
        else:
            return None
        if len(lok) > 1 and np.allclose(lok[0], lok[-1]):
            lok = lok[:-1]
        if len(lok) < 3:
            return None
        Mpl = upl.get_local_placement(el.ObjectPlacement)
        Msp = upl.get_axis2placement(solid.Position) if solid.Position else np.eye(4)
        M = Mpl @ Msp
        # bare profiler som ligger i et vannrett plan
        if abs(M[2][2]) < 0.999:
            return None
        s = 1.0 / self.tilp(1.0)
        verden = [((M @ np.array([x, y, 0.0, 1.0]))[:2] * s).tolist() for x, y in lok]
        return solid, M, verden

    def _terreng_data(self, el):
        if not el.is_a("IfcGeographicElement"):
            return None
        d = uel.get_pset(el, "ViddeArch_Terreng") or {}
        try:
            om = [[float(v) for v in q.split(",")[:2]] for q in (d.get("Omriss") or "").split(";") if q]
            pk = [[float(v) for v in q.split(",")[:3]] for q in (d.get("Punkter") or "").split(";") if q]
        except ValueError:
            return None
        return (om, pk, float(d.get("Tykkelse") or 1.0)) if len(om) >= 3 else None

    def _hull_i(self, el):
        """Hull (IfcOpeningElement fra Hull-verktøyet) i et dekke eller tak, med omriss – får egne hjørnehåndtak."""
        if not (el.is_a("IfcSlab") or el.is_a("IfcRoof")):
            return []
        ut = []
        for rel in getattr(el, "HasOpenings", []) or []:
            o = rel.RelatedOpeningElement
            try:
                i = self._omriss_info(o)
            except Exception:
                i = None
            if i:
                ut.append({"id": o.GlobalId, "omriss": [[round(x, 4), round(y, 4)] for x, y in i[2]]})
        return ut

    def _morph_plassering(self, el):
        import ifcopenshell.util.placement as upl
        M_ = np.array(upl.get_local_placement(el.ObjectPlacement), float)
        M_[:3, 3] *= self.skala
        return M_

    def omriss_av(self, el):
        # morph og terrengflater: omrisset er lagret som parameter (morph i lokale koordinater)
        if el.is_a("IfcBuildingElementProxy") and hasattr(self, "morph_data"):
            d = self.morph_data(el.GlobalId)
            if d and not d["fri"] and d["omriss"]:
                M_ = self._morph_plassering(el)
                return [[round(float(q[0]), 4), round(float(q[1]), 4)] for q in (M_ @ np.array([p[0], p[1], 0.0, 1.0]) for p in d["omriss"])]
        if el.is_a("IfcGeographicElement"):
            tf = uel.get_pset(el, "ViddeArch_Terrengflate")
            if tf and tf.get("Punkter"):
                return [[round(float(a), 4), round(float(b), 4)] for a, b in (q.split(",") for q in tf["Punkter"].split(";") if q)]
        t = self._terreng_data(el)
        if t:
            return [[round(x, 4), round(y, 4)] for x, y in t[0]]
        if el.is_a("IfcRoof") and hasattr(self, "tak_data"):
            d = self.tak_data(el)
            return [[round(x, 4), round(y, 4)] for x, y in d["punkter"]] if d else None
        try:
            i = self._omriss_info(el)
        except Exception:
            return None
        return [[round(x, 4), round(y, 4)] for x, y in i[2]] if i else None

    def endre_omriss(self, gid, punkter):
        from shapely.geometry import Polygon
        try:
            el = self.f.by_guid(gid)
        except RuntimeError:
            raise ValueError("Delen finnes ikke lenger")
        if el.is_a("IfcRoof") and hasattr(self, "tak_data") and self.tak_data(el):
            return self.endre_tak(gid, punkter=[[float(p[0]), float(p[1])] for p in punkter])
        if el.is_a("IfcBuildingElementProxy") and hasattr(self, "morph_data"):
            d = self.morph_data(gid)
            if d and not d["fri"]:
                pts = self._sjekk_omriss(punkter, "Formen", 0.0001)
                Mi = np.linalg.inv(self._morph_plassering(el))
                lok = [tuple((Mi @ np.array([float(x), float(y), 0.0, 1.0]))[:2]) for x, y in pts]
                from shapely.geometry import Polygon as _P
                if not _P(lok).exterior.is_ccw:
                    lok = lok[::-1]
                return self.endre_morph(gid, punkter=lok)
        if el.is_a("IfcGeographicElement") and uel.get_pset(el, "ViddeArch_Terrengflate"):
            return self.endre_terrengflate_omriss(gid, punkter)
        t = self._terreng_data(el)
        if t:
            punkter = self._sjekk_omriss(punkter, "Terrenget")
            return self.terreng(punkter, t[1], t[2])
        info = self._omriss_info(el)
        if info is None:
            raise ValueError("Formen til denne delen kan ikke endres med hjørnehåndtak")
        navn = {"IfcSlab": "Dekket", "IfcSpace": "Rommet", "IfcCovering": "Himlingen", "IfcRoof": "Taket", "IfcOpeningElement": "Hullet"}.get(el.is_a(), "Flaten")
        punkter = self._sjekk_omriss(punkter, navn)

        def fn():
            solid, M, _gammel = info
            Mi = np.linalg.inv(M)
            P = self.tilp
            lok = [(Mi @ np.array([P(x), P(y), M[2][3], 1.0]))[:2] for x, y in punkter]
            if Polygon(lok).exterior.is_ccw is False:
                lok = lok[::-1]
            pts = [self.f.createIfcCartesianPoint([float(x), float(y)]) for x, y in lok]
            pl = self.f.createIfcPolyline(pts + [pts[0]])
            gammel = solid.SweptArea
            ny = self.f.createIfcArbitraryClosedProfileDef("AREA", gammel.ProfileName, pl)
            solid.SweptArea = ny
            try:
                uel.remove_deep2(self.f, gammel)
            except Exception:
                pass
            poly = Polygon(punkter)
            if el.is_a("IfcSpace"):
                q = uel.get_pset(el, "Qto_SpaceBaseQuantities") or {}
                if q.get("id"):
                    API("pset.edit_qto", self.f, qto=self.f.by_id(q["id"]), properties={"NetFloorArea": poly.area, "GrossFloorArea": poly.area, "NetPerimeter": P(poly.length)})
            berort = {gid}
            for rel in getattr(el, "VoidsElements", []) or []:
                berort.add(rel.RelatingBuildingElement.GlobalId)  # dekket/taket med hullet tegnes på nytt
            for rel in getattr(el, "HasOpenings", []) or []:
                berort.add(rel.RelatedOpeningElement.GlobalId)
            return {"id": gid, "areal": round(poly.area, 3)}, berort
        return self.kjor(fn)

    def bue_kant(self, gid, indeks, punkt):
        """Gjør kant nr. indeks om til en bue gjennom punktet (som «bue en kant» i ArchiCAD). Buen deles i korte rette biter
        (høyst 150 mm og 5°), så flaten beholder et vanlig omriss som kan endres videre."""
        try:
            el = self.f.by_guid(gid) if gid else None
        except RuntimeError:
            el = None
        om = self.omriss_av(el) if el is not None else None
        if not om:
            raise ValueError("Formen til denne delen kan ikke endres med hjørnehåndtak")
        n = len(om)
        i, j = int(indeks) % n, (int(indeks) + 1) % n
        a, b, c = np.array(om[i], float), np.array(om[j], float), np.array(punkt[:2], float)
        # sirkelen gjennom a, b og c
        d = 2 * (a[0] * (b[1] - c[1]) + b[0] * (c[1] - a[1]) + c[0] * (a[1] - b[1]))
        if abs(d) < 1e-9:
            raise ValueError("Punktet ligger på kanten – dra det ut fra kanten for å lage en bue")
        ux = ((a @ a) * (b[1] - c[1]) + (b @ b) * (c[1] - a[1]) + (c @ c) * (a[1] - b[1])) / d
        uy = ((a @ a) * (c[0] - b[0]) + (b @ b) * (a[0] - c[0]) + (c @ c) * (b[0] - a[0])) / d
        m = np.array([ux, uy])
        r = float(np.linalg.norm(a - m))
        va, vb, vc = (math.atan2(*(q - m)[::-1]) for q in (a, b, c))
        sweep = (vb - va) % (2 * math.pi)
        if (vc - va) % (2 * math.pi) > sweep:
            sweep -= 2 * math.pi  # gå den veien som passerer punktet
        biter = max(2, int(math.ceil(max(abs(sweep) * r / 0.15, abs(math.degrees(sweep)) / 5))))
        nye = [[float(m[0] + r * math.cos(va + sweep * k / biter)), float(m[1] + r * math.sin(va + sweep * k / biter))] for k in range(1, biter)]
        pts = [list(map(float, q)) for q in om]
        pts[i + 1:i + 1] = nye
        return self.endre_omriss(gid, pts)

    def forskyv_omriss(self, gid, avstand):
        """Forskyver alle kantene på en flate (dekke, rom, himling, tak, terreng, skravur) parallelt: + utover, − innover.
        Hjørnene holdes skarpe (gjæret), buer følger med."""
        from shapely.geometry import Polygon
        try:
            el = self.f.by_guid(gid)
        except RuntimeError:
            raise ValueError("Delen finnes ikke lenger") from None
        d = float(avstand)
        if abs(d) < 1e-4:
            raise ValueError("Avstanden kan ikke være null")
        om = self.omriss_av(el)
        if not om or len(om) < 3:
            raise ValueError("Denne delen har ikke et omriss som kan forskyves")
        p = Polygon(om)
        if not p.is_valid:
            p = p.buffer(0)
        ny = p.buffer(d, join_style=2, mitre_limit=10.0)
        if ny.is_empty or ny.geom_type != "Polygon" or ny.area < 0.01:
            raise ValueError("Flaten blir borte eller deles i flere biter med så stor forskyvning innover")
        pts = [[round(x, 4), round(y, 4)] for x, y in list(ny.exterior.coords)[:-1]]
        return self.endre_omriss(gid, pts)

    def forskyv_kant(self, gid, indeks, avstand):
        """Forskyver kant nr. indeks (fra hjørne indeks til indeks+1) parallelt utover (+) eller innover (−)."""
        try:
            el = self.f.by_guid(gid) if gid else None
        except RuntimeError:
            el = None
        om = self.omriss_av(el) if el is not None else None
        if not om:
            raise ValueError("Formen til denne delen kan ikke endres med hjørnehåndtak")
        pts = [np.array(p, float) for p in om]
        n = len(pts)
        i, j = int(indeks) % n, (int(indeks) + 1) % n
        from shapely.geometry import Polygon
        ccw = Polygon(om).exterior.is_ccw
        d = pts[j] - pts[i]
        L = np.linalg.norm(d)
        if L < 1e-9:
            raise ValueError("Kanten er for kort")
        nrm = np.array([d[1], -d[0]]) / L if ccw else np.array([-d[1], d[0]]) / L  # utover
        a0, a1 = pts[i] + nrm * float(avstand), pts[j] + nrm * float(avstand)

        def skjaer(p, r, q, s_):
            # skjæringen mellom linjen p + t·r og linjen q + u·s_; parallelle linjer gir bare forskjøvet punkt
            k = r[0] * s_[1] - r[1] * s_[0]
            if abs(k) < 1e-9:
                return None
            t = ((q[0] - p[0]) * s_[1] - (q[1] - p[1]) * s_[0]) / k
            return p + t * r
        forrige, neste = pts[(i - 1) % n], pts[(j + 1) % n]
        ni = skjaer(a0, d, forrige, pts[i] - forrige)
        nj = skjaer(a0, d, pts[j], neste - pts[j])
        pts[i] = ni if ni is not None else a0
        pts[j] = nj if nj is not None else a1  # nabokantene beholder retningen sin, som i ArchiCAD
        return self.endre_omriss(gid, [p.tolist() for p in pts])
