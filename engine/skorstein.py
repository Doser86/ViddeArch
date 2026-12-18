# Skorstein/pipe (IfcChimney): murt eller stålpipe fra en etasje opp gjennom dekker og tak.
# Toppen settes automatisk minst 0,8 m over takflaten der pipa står (regelverdi, kan endres), og hull i dekker og tak
# lages og holdes oppdatert når taket endres.
import math
import numpy as np
import ifcopenshell.util.element as uel
import ifcopenshell.api
API = ifcopenshell.api.run

OVER_TAK = 0.8  # minste høyde over takflaten (m)


class Skorstein:
    def _tak_hoyde_over(self, poly):
        """Høyeste takflate (z) over et omriss, eller None."""
        from shapely.geometry import Polygon, Point
        best = None
        # punkter rett utenfor pipa (der er takflaten også når hullet for pipa er laget)
        ring = poly.buffer(0.06, join_style=2).exterior
        pts = [tuple(ring.interpolate(i / 24, normalized=True).coords[0]) for i in range(24)]
        for el in self.alle("IfcRoof"):
            mh = self._mesh(el)
            if not mh:
                continue
            v, f = mh
            for tri in v[f]:
                xy = tri[:, :2]
                A = np.array([[xy[1, 0] - xy[0, 0], xy[2, 0] - xy[0, 0]], [xy[1, 1] - xy[0, 1], xy[2, 1] - xy[0, 1]]])
                if abs(np.linalg.det(A)) < 1e-9:
                    continue
                for p in pts:
                    s, t = np.linalg.solve(A, np.array(p) - xy[0])
                    if s >= -1e-6 and t >= -1e-6 and s + t <= 1 + 1e-6:
                        z = tri[0, 2] + s * (tri[1, 2] - tri[0, 2]) + t * (tri[2, 2] - tri[0, 2])
                        best = z if best is None else max(best, z)
        return best

    def _skorstein_omriss(self, d):
        from shapely.geometry import Polygon, Point
        x, y = d["x"], d["y"]
        if d["form"] == "rund":
            return Point(x, y).buffer(d["bredde"] / 2, 32)
        b, t = d["bredde"] / 2, d["dybde"] / 2
        c, s = math.cos(math.radians(d["vinkel"])), math.sin(math.radians(d["vinkel"]))
        return Polygon([(x + c * u - s * w, y + s * u + c * w) for u, w in ((-b, -t), (b, -t), (b, t), (-b, t))])

    def skorstein_data(self, el):
        d = uel.get_pset(el, "ViddeArch_Skorstein") or {}
        if not d:
            return None
        return {"x": float(d["X"]), "y": float(d["Y"]), "form": d.get("Form", "rektangel"), "bredde": float(d["Bredde"]), "dybde": float(d.get("Dybde", d["Bredde"])),
                "vinkel": float(d.get("Vinkel", 0)), "lop": float(d.get("Lop", 0.2)), "bunn": float(d["Bunn"]), "overTak": float(d.get("OverTak", OVER_TAK)),
                "topp": float(d["Topp"]) if d.get("Topp") not in (None, "") else None, "materiale": d.get("Materiale", "tegl")}

    def skorstein_egenskaper(self, el):
        d = self.skorstein_data(el)
        if d:
            d["toppNaa"] = round(self._skorstein_topp(d), 3)
        return d

    def skorstein(self, punkt, etasje_id, form="rektangel", bredde=0.6, dybde=0.6, vinkel=0.0, lop=0.2, over_tak=OVER_TAK, topp=None, materiale="tegl"):
        """Pipe med røykløp (lop = løpets diameter). Toppen = høyeste takflate over pipa + over_tak, eller fast topp (kote, m)."""
        if form not in ("rektangel", "rund"):
            raise ValueError("Ukjent form på pipa")
        bredde, dybde, lop = float(bredde), float(dybde if form == "rektangel" else bredde), float(lop)
        if bredde < 0.15 or dybde < 0.15:
            raise ValueError("Pipa må være minst 150 mm")
        if not (0.08 <= lop <= min(bredde, dybde) - 0.06):
            raise ValueError("Røykløpet må være minst 80 mm og ha minst 30 mm vegg rundt")
        e, kote, eh = self._etasje_info(etasje_id)
        d = {"x": float(punkt[0]), "y": float(punkt[1]), "form": form, "bredde": bredde, "dybde": dybde, "vinkel": float(vinkel), "lop": lop,
             "bunn": kote, "overTak": float(over_tak), "topp": None if topp in (None, "") else float(topp), "materiale": materiale}

        def fn():
            el = API("root.create_entity", self.f, ifc_class="IfcChimney", name="Pipe")
            API("spatial.assign_container", self.f, relating_structure=e, products=[el])
            b = self._bygg_skorstein(el, d)
            return {"id": el.GlobalId, "topp": round(self._skorstein_topp(d), 3)}, b | {el.GlobalId}
        return self.kjor(fn)

    def _skorstein_topp(self, d):
        if d.get("topp") is not None:
            return d["topp"]
        z = self._tak_hoyde_over(self._skorstein_omriss(d))
        return (z + d["overTak"]) if z is not None else d["bunn"] + 3.0

    def _bygg_skorstein(self, el, d):
        P = self.tilp
        topp = self._skorstein_topp(d)
        if topp - d["bunn"] < 0.5:
            raise ValueError("Toppen av pipa er for lav")
        omr = self._skorstein_omriss(d)
        from shapely.geometry import Point
        lop = Point(d["x"], d["y"]).buffer(d["lop"] / 2, 24)
        mk = lambda pts: self.f.createIfcPolyline([self.f.createIfcCartesianPoint([P(x), P(y)]) for x, y in pts] + [self.f.createIfcCartesianPoint([P(pts[0][0]), P(pts[0][1])])])
        prof = self.f.createIfcArbitraryProfileDefWithVoids("AREA", "Pipe", mk(list(omr.exterior.coords)[:-1]), [mk(list(lop.exterior.coords)[:-1])])
        pos = self.f.createIfcAxis2Placement3D(self.f.createIfcCartesianPoint([0.0, 0.0, P(d["bunn"])]), None, None)
        solid = self.f.createIfcExtrudedAreaSolid(prof, pos, self.f.createIfcDirection([0.0, 0.0, 1.0]), P(topp - d["bunn"]))
        gml = el.Representation
        rep = self.f.createIfcShapeRepresentation(self.body, "Body", "SweptSolid", [solid])
        if gml:
            for r in list(gml.Representations):
                API("geometry.unassign_representation", self.f, product=el, representation=r)
                API("geometry.remove_representation", self.f, representation=r)
        API("geometry.assign_representation", self.f, product=el, representation=rep)
        API("geometry.edit_object_placement", self.f, product=el, matrix=np.eye(4), is_si=False)
        farge = {"tegl": ("Tegl pipe", (0.62, 0.3, 0.22)), "puss": ("Pusset pipe", (0.86, 0.85, 0.82)), "stal": ("Stålpipe", (0.25, 0.26, 0.28))}.get(d["materiale"], ("Tegl pipe", (0.62, 0.3, 0.22)))
        try:
            API("style.assign_item_style", self.f, item=solid, style=self._overflatestil(farge[0], farge[1]))
        except Exception:
            pass
        self._pset(el, "ViddeArch_Skorstein", {"X": d["x"], "Y": d["y"], "Form": d["form"], "Bredde": d["bredde"], "Dybde": d["dybde"], "Vinkel": d["vinkel"],
                                                "Lop": d["lop"], "Bunn": d["bunn"], "OverTak": d["overTak"], "Topp": "" if d.get("topp") is None else d["topp"],
                                                "Materiale": d["materiale"]})
        self._pset(el, "Pset_ChimneyCommon", {"NumberOfDrafts": 1})
        return self._skorstein_hull(el, d, topp)

    def _skorstein_hull(self, el, d, topp):
        """Hull i dekkene og takene pipa går gjennom (gamle hull fjernes først)."""
        berort = set()
        for o in list(self.f.by_type("IfcOpeningElement")):
            p = uel.get_pset(o, "ViddeArch_SkorsteinHull")
            if p and p.get("Pipe") == el.GlobalId:
                for rel in list(getattr(o, "VoidsElements", []) or []):
                    berort.add(rel.RelatingBuildingElement.GlobalId)
                API("root.remove_product", self.f, product=o)
        omr = self._skorstein_omriss(d).buffer(0.01, join_style=2)
        P = self.tilp
        for kand in list(self.alle("IfcSlab")) + list(self.alle("IfcRoof")):
            mh = self._mesh(kand)
            if not mh:
                continue
            v, f = mh
            zmin, zmax = float(v[:, 2].min()), float(v[:, 2].max())
            if zmax <= d["bunn"] + 0.05 or zmin >= topp:
                continue
            from shapely.geometry import MultiPoint
            if not MultiPoint([tuple(q) for q in v[:, :2]]).convex_hull.intersects(omr):
                continue
            sb = self._sb()
            o = API("root.create_entity", self.f, ifc_class="IfcOpeningElement", name="Hull for pipe")
            pr = sb.profile(sb.polyline([(P(x), P(y)) for x, y in list(omr.exterior.coords)[:-1]], closed=True))
            fast = sb.extrude(pr, magnitude=P(zmax - zmin + 0.2), position=(0.0, 0.0, P(-0.1)))
            API("geometry.assign_representation", self.f, product=o, representation=sb.get_representation(self.body, [fast]))
            self._plasser_si(o, np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, zmin], [0, 0, 0, 1]], float))
            API("feature.add_feature", self.f, feature=o, element=kand)
            self._pset(o, "ViddeArch_SkorsteinHull", {"Pipe": el.GlobalId})
            berort.add(kand.GlobalId)
        return berort

    def endre_skorstein(self, gid, **endring):
        el = self.f.by_guid(gid)
        d = self.skorstein_data(el)
        if d is None:
            raise ValueError("Dette er ikke en pipe laget i ViddeArch")
        for k, v in endring.items():
            if k == "topp":
                d["topp"] = None if v in (None, "") else float(v)
            elif v is not None:
                d[k] = float(v) if k not in ("form", "materiale") else v
        if d["form"] == "rund":
            d["dybde"] = d["bredde"]
        if not (0.08 <= d["lop"] <= min(d["bredde"], d["dybde"]) - 0.06):
            raise ValueError("Røykløpet må være minst 80 mm og ha minst 30 mm vegg rundt")

        def fn():
            b = self._bygg_skorstein(el, d)
            return {"id": gid, "topp": round(self._skorstein_topp(d), 3)}, b | {gid}
        return self.kjor(fn)

    def oppdater_skorsteiner(self):
        """Etter at et tak eller dekke er bygd på nytt: ny topp og nye hull for alle piper."""
        berort = set()
        for el in self.f.by_type("IfcChimney"):
            d = self.skorstein_data(el)
            if d:
                try:
                    berort |= self._bygg_skorstein(el, d) | {el.GlobalId}
                except ValueError:
                    pass
        return berort
