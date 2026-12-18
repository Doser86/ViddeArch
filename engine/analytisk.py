# ViddeArch – analytisk konstruksjonsmodell (som Structural Analytical Model i ArchiCAD): bærende søyler og bjelker blir
# stavelementer (IfcStructuralCurveMember) i senterlinjen, bærende vegger og dekker blir flateelementer
# (IfcStructuralSurfaceMember) i midtplanet, knutepunkter slås sammen (IfcStructuralPointConnection) og fundamentene
# nederst får opplager. Modellen ligger i IFC-fila (IfcStructuralAnalysisModel) og kan tas inn i beregningsprogram.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import numpy as np
import ifcopenshell.api
import ifcopenshell.guid
import ifcopenshell.util.element as uel

API = ifcopenshell.api.run
NAVN = "Analytisk modell (ViddeArch)"


class Analytisk:
    def _baerende(self, el):
        k = el.is_a()
        if k in ("IfcColumn", "IfcBeam"):
            v = (uel.get_pset(el, "Pset_ColumnCommon" if k == "IfcColumn" else "Pset_BeamCommon") or {}).get("LoadBearing")
            return v is not False
        if k == "IfcWall":
            return bool((uel.get_pset(el, "Pset_WallCommon") or {}).get("LoadBearing"))
        if k == "IfcSlab":
            v = (uel.get_pset(el, "Pset_SlabCommon") or {}).get("LoadBearing")
            return v is not False
        return False

    def _analysemodell(self):
        return next((m for m in self.f.by_type("IfcStructuralAnalysisModel") if m.Name == NAVN), None)

    def _fjern_analytisk(self):
        m = self._analysemodell()
        if m is None:
            return 0
        n = 0
        for rel in list(getattr(m, "IsGroupedBy", None) or []):
            for o in list(rel.RelatedObjects):
                API("root.remove_product", self.f, product=o)
                n += 1
        for c in list(self.f.by_type("IfcBoundaryNodeCondition")):
            try:
                self.f.remove(c)
            except Exception:
                pass
        API("root.remove_product", self.f, product=m)
        return n

    def _toppologi(self, pts, flate=False):
        """Topologi-representasjon (kant eller flate) i meter → prosjektenheter."""
        P = self.tilp
        vp = [self.f.createIfcVertexPoint(self.f.createIfcCartesianPoint([P(float(c)) for c in q])) for q in pts]
        if not flate:
            item = self.f.createIfcEdge(vp[0], vp[1])
            typ = "Edge"
        else:
            loop = self.f.createIfcPolyLoop([v.VertexGeometry for v in vp])
            item = self.f.createIfcFace([self.f.createIfcFaceOuterBound(loop, True)])
            typ = "Face"
        rep = self.f.createIfcTopologyRepresentation(self.body, "Reference", typ, [item])
        return self.f.createIfcProductDefinitionShape(None, None, [rep])

    def analytisk_modell(self, toleranse=0.05):
        """Lager (eller lager på nytt) den analytiske modellen fra de bærende delene."""
        toleranse = float(toleranse)

        def fn():
            self._fjern_analytisk()
            m = API("structural.add_structural_analysis_model", self.f)
            m.Name = NAVN
            m.PredefinedType = "LOADING_3D"
            staver, flater, knuter = [], [], []

            def knute(q):
                q = np.asarray(q, float)
                for k in knuter:
                    if np.linalg.norm(k["p"] - q) < toleranse:
                        return k
                k = {"p": q, "staver": [], "nr": len(knuter) + 1}
                knuter.append(k)
                return k
            # søyler og bjelker
            for el in list(self.f.by_type("IfcColumn")) + list(self.f.by_type("IfcBeam")):
                if not self._baerende(el) or (hasattr(self, "skjult_alternativ") and self.skjult_alternativ(el)):
                    continue
                mh = self._mesh(el)
                if not mh:
                    continue
                v = mh[0]
                if el.is_a("IfcColumn"):
                    c = v[:, :2].mean(0)
                    a, b = np.array([c[0], c[1], v[:, 2].min()]), np.array([c[0], c[1], v[:, 2].max()])
                else:
                    bx = self._bjelke_boks(el) if hasattr(self, "_bjelke_boks") else None
                    if not bx:
                        continue
                    nm = (bx["n0"] + bx["n1"]) / 2
                    zc = (bx["z0"] + bx["z1"]) / 2
                    d, n = bx["d"], bx["n"]
                    a = np.array([*(d * bx["t0"] + n * nm), zc])
                    b = np.array([*(d * bx["t1"] + n * nm), zc])
                staver.append({"el": el, "a": a, "b": b})
            # bærende vegger (midtplanet) og dekker (midtplanet)
            for w in self.f.by_type("IfcWall"):
                if not self._baerende(w):
                    continue
                ak = self._vegg_akse(w)
                if not ak:
                    continue
                p1, p2 = np.array(ak[0][:2]), np.array(ak[1][:2])
                z0 = float(ak[0][2])
                H = float(self._vegg_hoyde(w))
                T = float(ak[3] or 0.2)
                y0 = float(self._vegg_y0(w))
                u = (p2 - p1) / max(np.linalg.norm(p2 - p1), 1e-9)
                nrm = np.array([-u[1], u[0]])
                o = nrm * (y0 + T / 2)
                q1, q2 = p1 + o, p2 + o
                flater.append({"el": w, "pts": [[*q1, z0], [*q2, z0], [*q2, z0 + H], [*q1, z0 + H]], "t": T})
            for s in self.f.by_type("IfcSlab"):
                if not self._baerende(s) or uel.get_predefined_type(s) == "ROOF":
                    continue
                poly, zt = self._dekke_topp(s) if hasattr(self, "_dekke_topp") else (None, None)
                mh = self._mesh(s)
                if poly is None or not mh:
                    continue
                tk = float(zt - mh[0][:, 2].min())
                zm = zt - tk / 2
                for g_ in getattr(poly, "geoms", [poly]):
                    pts = [[x, y, zm] for x, y in list(g_.simplify(0.01).exterior.coords)[:-1]]
                    if len(pts) >= 3:
                        flater.append({"el": s, "pts": pts, "t": tk})
            if not staver and not flater:
                raise ValueError("Fant ingen bærende søyler, bjelker, vegger eller dekker å lage analytisk modell av")
            produkter = []
            for st in staver:
                cm = API("root.create_entity", self.f, ifc_class="IfcStructuralCurveMember", name=f"Stav – {st['el'].Name or st['el'].is_a()}")
                cm.PredefinedType = "RIGID_JOINED_MEMBER"
                cm.Axis = self.f.createIfcDirection([0.0, 0.0, 1.0] if st["el"].is_a("IfcBeam") else [1.0, 0.0, 0.0])
                cm.Representation = self._toppologi([st["a"], st["b"]])
                API("structural.assign_product", self.f, relating_product=st["el"], related_object=cm)
                st["ifc"] = cm
                produkter.append(cm)
                for q in (st["a"], st["b"]):
                    knute(q)["staver"].append(cm)
            for fl in flater:
                sm = API("root.create_entity", self.f, ifc_class="IfcStructuralSurfaceMember", name=f"Flate – {fl['el'].Name or fl['el'].is_a()}")
                sm.PredefinedType = "SHELL"
                sm.Thickness = self.tilp(fl["t"])
                sm.Representation = self._toppologi(fl["pts"], flate=True)
                API("structural.assign_product", self.f, relating_product=fl["el"], related_object=sm)
                fl["ifc"] = sm
                produkter.append(sm)
                for q in fl["pts"]:
                    knute(q)["staver"].append(sm)
            # knutepunkter, og opplager (fast innspent) på de laveste
            zmin = min(k["p"][2] for k in knuter) if knuter else 0.0
            for k in knuter:
                if len(k["staver"]) < 2 and k["p"][2] > zmin + 0.3:
                    continue
                pc = API("root.create_entity", self.f, ifc_class="IfcStructuralPointConnection", name=f"Knute {k['nr']}")
                vp = self.f.createIfcVertexPoint(self.f.createIfcCartesianPoint([self.tilp(float(c)) for c in k["p"]]))
                pc.Representation = self.f.createIfcProductDefinitionShape(None, None, [self.f.createIfcTopologyRepresentation(self.body, "Reference", "Vertex", [vp])])
                if k["p"][2] <= zmin + 0.3:
                    pc.AppliedCondition = self.f.createIfcBoundaryNodeCondition("Fast innspent",
                        self.f.createIfcBoolean(True), self.f.createIfcBoolean(True), self.f.createIfcBoolean(True),
                        self.f.createIfcBoolean(True), self.f.createIfcBoolean(True), self.f.createIfcBoolean(True))
                produkter.append(pc)
                for mem in k["staver"]:
                    self.f.createIfcRelConnectsStructuralMember(ifcopenshell.guid.new(), None, None, None, mem, pc, None, None, None, None)
            API("structural.assign_structural_analysis_model", self.f, products=produkter, structural_analysis_model=m)
            byg = (self.f.by_type("IfcBuilding") or [None])[0]
            if byg is not None:
                try:
                    API("structural.assign_to_building", self.f, structural_analysis_model=m, building=byg)
                except Exception:
                    pass
            return {"staver": len(staver), "flater": len(flater), "knuter": sum(1 for p in produkter if p.is_a("IfcStructuralPointConnection")),
                    "opplager": sum(1 for k in knuter if k["p"][2] <= zmin + 0.3)}, set()
        return self.kjor(fn)[0]

    def analytisk_geometri(self):
        """Linjer og flater fra den analytiske modellen, i meter, til visning i 3D."""
        m = self._analysemodell()
        if m is None:
            return {"staver": [], "flater": [], "knuter": []}
        s = 1.0 / self.tilp(1.0)
        ut = {"staver": [], "flater": [], "knuter": []}
        for rel in getattr(m, "IsGroupedBy", None) or []:
            for o in rel.RelatedObjects:
                rep = o.Representation.Representations[0] if o.Representation else None
                if rep is None:
                    continue
                it = rep.Items[0]
                if it.is_a("IfcEdge"):
                    a, b = it.EdgeStart.VertexGeometry.Coordinates, it.EdgeEnd.VertexGeometry.Coordinates
                    ut["staver"].append([[c * s for c in a], [c * s for c in b]])
                elif it.is_a("IfcFace"):
                    ut["flater"].append([[c * s for c in q.Coordinates] for q in it.Bounds[0].Bound.Polygon])
                elif it.is_a("IfcVertexPoint"):
                    ut["knuter"].append({"p": [c * s for c in it.VertexGeometry.Coordinates], "opplager": o.AppliedCondition is not None})
        return ut

    def fjern_analytisk_modell(self):
        def fn():
            n = self._fjern_analytisk()
            if not n:
                raise ValueError("Prosjektet har ingen analytisk modell")
            return {"fjernet": n}, set()
        return self.kjor(fn)[0]
