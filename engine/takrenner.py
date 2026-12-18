# Takrenner og nedløp (som takrennetilbehøret i ArchiCAD): langs takfoten på et tak, med nedløp ned til bakken.
# Rennene følger de laveste horisontale kantene på taket, så de virker for saltak, valm, pulttak og L/T-tak.
# IFC: IfcPipeSegment GUTTER for rennene og IfcPipeSegment RIGIDSEGMENT for nedløpene, pset ViddeArch_Takrenne.
import math
import numpy as np
import ifcopenshell.util.element as uel
import ifcopenshell.api
API = ifcopenshell.api.run


class Takrenner:
    def _takdeler(self, tak):
        deler = [tak] if tak.Representation else []
        for d in uel.get_decomposition(tak) or []:
            if d.Representation:
                deler.append(d)
        return deler

    def _takfotlinjer(self, tak):
        """De laveste horisontale kantene på taket (i verdenskoordinater, meter) med retning utover."""
        segs = []
        alle = []
        for d in self._takdeler(tak):
            m = self._mesh(d)
            if m:
                alle.append(m)
        if not alle:
            raise ValueError("Fant ikke geometrien til taket")
        zmin = min(float(v[:, 2].min()) for v, f in alle)
        for v, f in alle:
            for tri in f:
                for i in range(3):
                    a, b, c = v[tri[i]], v[tri[(i + 1) % 3]], v[tri[(i + 2) % 3]]
                    if a[2] - zmin > 0.02 or b[2] - zmin > 0.02:
                        continue
                    d = b[:2] - a[:2]
                    L = float(np.hypot(*d))
                    if L < 0.3:
                        continue
                    u = d / L
                    nrm = np.array([u[1], -u[0]])
                    # utover = bort fra trekantens tredje hjørne (som ligger inne på taket)
                    if float(np.dot(c[:2] - a[:2], nrm)) > 0:
                        nrm = -nrm
                    if abs(float(np.dot(c[:2] - a[:2], nrm))) < 0.01 and c[2] - zmin < 0.02:
                        continue  # flat bunnflate: ingen retning
                    segs.append((a[:2].copy(), b[:2].copy(), nrm))
        # slå sammen like kanter på samme linje (én renne per takfot)
        løp = []
        for a, b, n in segs:
            u = (b - a) / np.linalg.norm(b - a)
            funnet = False
            for r in løp:
                if abs(float(np.dot(r["u"], u))) > 0.999 and abs(float(np.dot(a - r["a"], r["n"]))) < 0.01 and float(np.dot(n, r["n"])) > 0.9:
                    t = [float(np.dot(p - r["a"], r["u"])) for p in (a, b)]
                    r["t0"], r["t1"] = min(r["t0"], *t), max(r["t1"], *t)
                    funnet = True
                    break
            if not funnet:
                løp.append({"a": a, "u": u, "n": n, "t0": min(0.0, float(np.dot(b - a, u))), "t1": max(0.0, float(np.dot(b - a, u)))})
        ut = []
        for r in løp:
            if r["t1"] - r["t0"] >= 0.5:
                ut.append((r["a"] + r["u"] * r["t0"], r["a"] + r["u"] * r["t1"], r["n"]))
        # renner som ligger rett innenfor en annen (topp og bunn av takfoten) – behold den ytterste
        ut2 = []
        for i, (p0, p1, n) in enumerate(ut):
            skjult = False
            for j, (q0, q1, m) in enumerate(ut):
                if i != j and float(np.dot(n, m)) > 0.99:
                    ds = float(np.dot(q0 - p0, n))
                    if 0.005 < ds < 0.5:
                        skjult = True
            if not skjult:
                ut2.append((p0, p1, n))
        if not ut2:
            raise ValueError("Fant ingen takfot på taket")
        return ut2, zmin

    def takrenner(self, tak_id, diameter=0.125, nedlop=0.075, bunn=None):
        """Legger takrenner langs takfoten og nedløp ned til bakken. diameter: renne (standard 125 mm), nedlop: nedløp (75 mm).
        Eksisterende takrenner på taket byttes ut."""
        tak = self.f.by_guid(tak_id)
        if not tak.is_a("IfcRoof"):
            raise ValueError("Velg et tak")
        diameter, nedlop = float(diameter), float(nedlop)
        if not (0.06 <= diameter <= 0.3):
            raise ValueError("Rennen må være mellom 60 og 300 mm")
        if not (0.04 <= nedlop <= 0.2):
            raise ValueError("Nedløpet må være mellom 40 og 200 mm")
        linjer, zmin = self._takfotlinjer(tak)
        if bunn is None:
            koter = [e["kote"] for e in self.etasjer() if e["kote"] <= zmin - 1.0]
            bunn = min([k for k in koter if k >= -0.01] or koter or [zmin - 2.5])
        bunn = float(bunn)
        r = diameter / 2
        P = self.tilp
        beh = self._beholder(tak)

        def fn():
            berort = set(self._fjern_takrenner(tak))
            # rennen: halvsirkel som profil, trukket langs takfoten, rett utenfor kanten
            renne = API("root.create_entity", self.f, ifc_class="IfcPipeSegment", name="Takrenne", predefined_type="GUTTER")
            solider = []
            nedlop_pkt = []
            td = self.tak_data(tak) if hasattr(self, "tak_data") else None
            utstikk = float(td["utstikk"]) if td else 0.0
            for p0, p1, n in linjer:
                u = (p1 - p0) / np.linalg.norm(p1 - p0)
                senter = lambda p: p + n * (r + 0.035)  # fri av takfotbordet (23 mm)
                L = float(np.linalg.norm(p1 - p0)) + 2 * (r + 0.035)
                start = senter(p0) - u * (r + 0.035)
                prof = []
                for i in range(17):
                    v = math.pi * i / 16
                    prof.append((r * math.cos(v), -r * math.sin(v)))
                indre = [(x * (r - 0.0006) / r, y * (r - 0.0006) / r) for x, y in reversed(prof)]
                cp = [self.f.createIfcCartesianPoint([P(x), P(y)]) for x, y in prof + indre]
                pdef = self.f.createIfcArbitraryClosedProfileDef("AREA", "Renne", self.f.createIfcPolyline(cp + [cp[0]]))
                pos = self.f.createIfcAxis2Placement3D(self.f.createIfcCartesianPoint([P(float(start[0])), P(float(start[1])), P(zmin)]),
                                                       self.f.createIfcDirection([float(u[0]), float(u[1]), 0.0]),
                                                       self.f.createIfcDirection([float(n[0]), float(n[1]), 0.0]))
                solider.append(self.f.createIfcExtrudedAreaSolid(pdef, pos, self.f.createIfcDirection([0.0, 0.0, 1.0]), P(L)))
                lengde = float(np.linalg.norm(p1 - p0))
                ender = [p1] if lengde <= 12 else [p0, p1]
                for e in ender:
                    q = senter(e) - u * (utstikk + 0.2) * (1 if e is p1 else -1)  # rett innenfor veggens ende
                    if all(float(np.linalg.norm(q - o[0])) > 0.6 for o in nedlop_pkt):
                        nedlop_pkt.append((q, n))
            rep = self.f.createIfcShapeRepresentation(self.body, "Body", "SweptSolid", solider)
            API("geometry.assign_representation", self.f, product=renne, representation=rep)
            API("geometry.edit_object_placement", self.f, product=renne, matrix=np.eye(4), is_si=False)
            self._pset(renne, "ViddeArch_Takrenne", {"Tak": tak.GlobalId, "Diameter": diameter, "Nedlop": nedlop, "Bunn": bunn,
                                                      "Lengde": round(sum(float(np.linalg.norm(b - a)) for a, b, _ in linjer), 3)})
            ut = [renne]
            for q, n in nedlop_pkt:
                rr = nedlop / 2
                ned = API("root.create_entity", self.f, ifc_class="IfcPipeSegment", name="Nedløp", predefined_type="RIGIDSEGMENT")
                sirk = self.f.createIfcCircleHollowProfileDef("AREA", "Nedløp", None, P(rr), P(0.0006))
                topp = zmin - r + 0.01
                # nedløpet går fra rennen, i en svanehals inn til veggen og ned langs veggen
                inn = max(0.0, (r + 0.035) + utstikk - (rr + 0.03))
                vegg = q - n * inn
                z1 = topp - 0.15
                z2 = z1 - inn  # 45°
                biter = []

                def bit(p, retning, lengde):
                    pos = self.f.createIfcAxis2Placement3D(self.f.createIfcCartesianPoint([P(float(p[0])), P(float(p[1])), P(float(p[2]))]),
                                                           self.f.createIfcDirection([float(x) for x in retning]),
                                                           self.f.createIfcDirection([0.0, 0.0, 1.0]) if abs(retning[2]) < 0.99 else None)
                    biter.append(self.f.createIfcExtrudedAreaSolid(sirk, pos, self.f.createIfcDirection([0.0, 0.0, 1.0]), P(lengde)))
                if inn > 0.05 and z2 - bunn > 0.5:
                    bit((q[0], q[1], z1), (0.0, 0.0, 1.0), topp - z1)
                    d3 = np.array([-n[0] * inn, -n[1] * inn, -inn])
                    L3 = float(np.linalg.norm(d3))
                    bit((q[0], q[1], z1), tuple(d3 / L3), L3)
                    bit((vegg[0], vegg[1], bunn + 0.1), (0.0, 0.0, 1.0), z2 - bunn - 0.1)
                else:
                    bit((q[0], q[1], bunn + 0.1), (0.0, 0.0, 1.0), max(0.2, topp - bunn - 0.1))
                API("geometry.assign_representation", self.f, product=ned,
                    representation=self.f.createIfcShapeRepresentation(self.body, "Body", "SweptSolid", biter))
                API("geometry.edit_object_placement", self.f, product=ned, matrix=np.eye(4), is_si=False)
                self._pset(ned, "ViddeArch_Takrenne", {"Tak": tak.GlobalId, "Nedlop": nedlop, "Lengde": round(float(topp - bunn - 0.1), 3)})
                ut.append(ned)
            stil = self._overflatestil("Takrenne", (0.22, 0.23, 0.25))
            for el in ut:
                for it in el.Representation.Representations[0].Items:
                    try:
                        API("style.assign_item_style", self.f, item=it, style=stil)
                    except Exception:
                        pass
                if beh:
                    API("spatial.assign_container", self.f, relating_structure=beh, products=[el])
            berort |= {e.GlobalId for e in ut} | {tak.GlobalId}
            return {"id": renne.GlobalId, "nedlop": len(nedlop_pkt), "lengde": round(sum(float(np.linalg.norm(b - a)) for a, b, _ in linjer), 2)}, berort
        return self.kjor(fn)

    def _takrenner_for(self, tak_guid):
        ut = []
        for el in self.f.by_type("IfcPipeSegment"):
            d = uel.get_pset(el, "ViddeArch_Takrenne")
            if d and d.get("Tak") == tak_guid:
                ut.append(el)
        return ut

    def _fjern_takrenner(self, tak):
        borte = []
        for el in self._takrenner_for(tak.GlobalId):
            borte.append(el.GlobalId)
            API("root.remove_product", self.f, product=el)
        return borte

    def takrenne_data(self, tak):
        r = [e for e in self._takrenner_for(tak.GlobalId) if e.PredefinedType == "GUTTER"]
        if not r:
            return None
        d = uel.get_pset(r[0], "ViddeArch_Takrenne") or {}
        return {"diameter": float(d.get("Diameter", 0.125)), "nedlop": float(d.get("Nedlop", 0.075))}

    def fjern_takrenner(self, tak_id):
        tak = self.f.by_guid(tak_id)

        def fn():
            b = self._fjern_takrenner(tak)
            if not b:
                raise ValueError("Taket har ingen takrenner")
            return {"fjernet": len(b)}, set(b) | {tak.GlobalId}
        return self.kjor(fn)
