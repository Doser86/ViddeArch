# Takfotbord og vindskier (som takkantene i ArchiCAD): bord langs takkantene, utenpå takets endeflate.
# Vannrette kanter får takfotbord, skrå kanter (gavler) får vindski. IFC: IfcMember (PredefinedType USERDEFINED «Vindski»).
import numpy as np
import ifcopenshell.util.element as uel
import ifcopenshell.api
API = ifcopenshell.api.run


class Kantbord:
    def _takkanter(self, tak):
        """Ytterkantene av takets toppflate: [(a, b, ut, cos)] i meter, ut = vannrett normal utover, cos = flatens helning."""
        mh = self._mesh(tak)
        if not mh:
            raise ValueError("Fant ikke geometrien til taket")
        v, f = mh
        rnd = lambda p: (round(float(p[0]), 3), round(float(p[1]), 3), round(float(p[2]), 3))
        teller = {}
        info = {}
        for t in f:
            p = v[t]
            n = np.cross(p[1] - p[0], p[2] - p[0])
            L = np.linalg.norm(n)
            if L < 1e-12 or n[2] / L < 0.15:
                continue
            for i in range(3):
                a, b, c = p[i], p[(i + 1) % 3], p[(i + 2) % 3]
                k = tuple(sorted([rnd(a), rnd(b)]))
                teller[k] = teller.get(k, 0) + 1
                info[k] = (a, b, c, n[2] / L)
        # kanter som deles av flere toppflater (møne, grater, interne trekantkanter) er ikke ytterkanter
        kanter = []
        for k, ant in teller.items():
            if ant != 1:
                continue
            a, b, c, cz = info[k]
            d = (b - a)[:2]
            Lh = float(np.linalg.norm(d))
            if Lh < 0.05:
                continue
            ut = np.array([d[1], -d[0]]) / Lh
            if float(np.dot(c[:2] - a[:2], ut)) > 0:
                ut = -ut
            kanter.append((a, b, ut, cz))
        # slå sammen kanter som ligger på samme linje
        sammen = []
        for a, b, ut, cz in kanter:
            for s in sammen:
                u = s["u"]
                w = b - a
                if abs(abs(float(np.dot(w, u)) / np.linalg.norm(w)) - 1) < 1e-4 and np.linalg.norm(np.cross(a - s["a"], u)) < 0.005 and float(np.dot(ut, s["ut"])) > 0.99:
                    ts = [float(np.dot(p - s["a"], u)) for p in (a, b)]
                    s["t0"], s["t1"] = min(s["t0"], *ts), max(s["t1"], *ts)
                    break
            else:
                w = b - a
                sammen.append({"a": a, "u": w / np.linalg.norm(w), "ut": ut, "cz": cz, "t0": 0.0, "t1": float(np.linalg.norm(w))})
        return [(s["a"] + s["u"] * s["t0"], s["a"] + s["u"] * s["t1"], s["ut"], s["cz"]) for s in sammen]

    def kantbord(self, tak_id, hoyde=None, tykkelse=0.023):
        """Takfotbord og vindskier langs takets ytterkanter. hoyde = hvor langt bordet går ned fra takflaten
        (standard: takets tykkelse + 50 mm, så endeflaten dekkes)."""
        tak = self.f.by_guid(tak_id)
        if not tak.is_a("IfcRoof"):
            raise ValueError("Velg et tak")
        td = self.tak_data(tak) if hasattr(self, "tak_data") else None
        t_tak = float(td["tykkelse"]) if td else 0.3
        tykkelse = float(tykkelse)
        if not (0.012 <= tykkelse <= 0.1):
            raise ValueError("Bordet må være mellom 12 og 100 mm tykt")
        kanter = self._takkanter(tak)
        if not kanter:
            raise ValueError("Fant ingen takkanter")
        P = self.tilp
        beh = self._beholder(tak)

        def fn():
            berort = set(self._fjern_kantbord(tak))
            items = []
            for a, b, ut, cz in kanter:
                H = float(hoyde) if hoyde not in (None, "") else t_tak / max(cz, 0.2) + 0.05
                e = b - a
                hl = float(np.linalg.norm(e[:2]))
                uh = np.array([e[0], e[1], 0.0]) / hl
                if float(np.cross(uh, [ut[0], ut[1], 0.0])[2]) < 0:
                    # lokal y (akse × ut) skal peke opp: tegn kanten fra den andre enden
                    a, b = b, a
                    e = b - a
                    uh = -uh
                # profil i planet (ut, opp), trukket skrått langs kanten
                pos = self.f.createIfcAxis2Placement3D(self.f.createIfcCartesianPoint([P(float(a[0])), P(float(a[1])), P(float(a[2]))]),
                                                       self.f.createIfcDirection([float(uh[0]), float(uh[1]), 0.0]),
                                                       self.f.createIfcDirection([float(ut[0]), float(ut[1]), 0.0]))
                prof = self.f.createIfcRectangleProfileDef("AREA", None, self.f.createIfcAxis2Placement2D(self.f.createIfcCartesianPoint([P(tykkelse / 2), P(-H / 2)]), None), P(tykkelse), P(H))
                dz = float(e[2])
                L3 = float(np.hypot(hl, dz))
                items.append(self.f.createIfcExtrudedAreaSolid(prof, pos, self.f.createIfcDirection([0.0, dz / L3, hl / L3]), P(L3)))
            el = API("root.create_entity", self.f, ifc_class="IfcMember", name="Vindskier og takfotbord")
            el.PredefinedType = "USERDEFINED"
            el.ObjectType = "Vindski"
            API("geometry.assign_representation", self.f, product=el, representation=self.f.createIfcShapeRepresentation(self.body, "Body", "SweptSolid", items))
            API("geometry.edit_object_placement", self.f, product=el, matrix=np.eye(4), is_si=False)
            if beh:
                API("spatial.assign_container", self.f, relating_structure=beh, products=[el])
            self._sett_materiale(el, "Vindski, malt gran 23 × 148", "wood", (0.94, 0.94, 0.92))
            self._pset(el, "ViddeArch_Kantbord", {"Tak": tak.GlobalId, "Hoyde": "" if hoyde in (None, "") else float(hoyde), "Tykkelse": tykkelse})
            lengde = round(sum(float(np.linalg.norm(b - a)) for a, b, _u, _c in kanter), 2)
            return {"id": el.GlobalId, "lengde": lengde}, berort | {el.GlobalId, tak.GlobalId}
        return self.kjor(fn)

    def _kantbord_for(self, g):
        return [m for m in self.f.by_type("IfcMember") if (uel.get_pset(m, "ViddeArch_Kantbord") or {}).get("Tak") == g]

    def _fjern_kantbord(self, tak):
        b = []
        for m in self._kantbord_for(tak.GlobalId):
            b.append(m.GlobalId)
            API("root.remove_product", self.f, product=m)
        return b

    def kantbord_data(self, tak):
        m = self._kantbord_for(tak.GlobalId)
        if not m:
            return None
        d = uel.get_pset(m[0], "ViddeArch_Kantbord") or {}
        return {"hoyde": None if d.get("Hoyde") in (None, "") else float(d["Hoyde"]), "tykkelse": float(d.get("Tykkelse", 0.023))}

    def fjern_kantbord(self, tak_id):
        tak = self.f.by_guid(tak_id)

        def fn():
            b = self._fjern_kantbord(tak)
            if not b:
                raise ValueError("Taket har ingen vindskier")
            return {"fjernet": len(b)}, set(b) | {tak.GlobalId}
        return self.kjor(fn)
