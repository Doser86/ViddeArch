# ViddeArch – stenderverk i vegger: bunnsvill, toppsviller, stendere c/c, og rundt dører og vinduer
# karmstendere, dobbeltstendere, overligger, losholt og kortstendere. Dimensjonene hentes fra sjiktet med
# rammeverk i veggtypen (f.eks. «Bindingsverk C24 48×198 c/c 600»). Hver del blir et eget IfcMember i et
# IfcElementAssembly, så de kommer med i IFC, mengder og kappliste.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import numpy as np
import ifcopenshell.api
import ifcopenshell.util.element as uel
import ifcopenshell.util.placement as upl

API = ifcopenshell.api.run
PSET = "ViddeArch_Stenderverk"
OVERLIGGER = 0.148  # høyde på overligger (to 48 mm på høykant), vanlig for småhus
KLARING = 0.01  # råhullet er 10 mm større enn karmen på hver side og over (til kiler og fuging)


class Stenderverk:
    def _rammesjikt(self, w):
        """(ramme, y0, y1): rammeverkssjiktet i veggen og dets plass på tvers av veggen (meter i veggens y-retning)."""
        for rel in getattr(w, "HasAssociations", []) or []:
            if rel.is_a("IfcRelAssociatesMaterial") and rel.RelatingMaterial.is_a("IfcMaterialLayerSetUsage"):
                u = rel.RelatingMaterial
                off = self.tilm(u.OffsetFromReferenceLine or 0)
                sign = 1.0 if (u.DirectionSense or "POSITIVE") == "POSITIVE" else -1.0
                acc = 0.0
                for ly in u.ForLayerSet.MaterialLayers:
                    t = self.tilm(ly.LayerThickness or 0)
                    r = self._mat_data(ly.Material).get("ramme") if ly.Material is not None else None
                    if r and r.get("b") and r.get("h") and not r.get("rutenett"):
                        a, b = off + sign * acc, off + sign * (acc + t)
                        return r, min(a, b), max(a, b)
                    acc += t
        return None

    def _stenderverk_for(self, w):
        return [a for a in self.f.by_type("IfcElementAssembly") if (uel.get_pset(a, PSET) or {}).get("Vegg") == w.GlobalId]

    def _fjern_stenderverk(self, w):
        b = set()
        for a in self._stenderverk_for(w):
            for rel in getattr(a, "IsDecomposedBy", []) or []:
                for d in list(rel.RelatedObjects):
                    b.add(d.GlobalId)
                    API("root.remove_product", self.f, product=d)
            b.add(a.GlobalId)
            API("root.remove_product", self.f, product=a)
        return b

    def stenderverk_data(self, w):
        d = uel.get_pset(w, PSET) or {}
        if not d.get("Aktiv"):
            return None
        a = self._stenderverk_for(w)
        q = (uel.get_pset(a[0], PSET) or {}) if a else {}
        return {"cc": float(d.get("Cc") or 0.6), "stendere": q.get("Stendere"), "lopemeter": q.get("Lopemeter"),
                "dimensjon": q.get("Dimensjon"), "deler": q.get("Deler")}

    def _stender_signatur(self, w):
        """Det stenderverket avhenger av: plassering, lengde, høyde, sjiktet og åpningene. Endres den, bygges det på nytt."""
        try:
            m = upl.get_local_placement(w.ObjectPlacement)
            ak = self._vegg_akse(w)
            rs = self._rammesjikt(w)
            aap = []
            for el, a0, a1 in self._aapninger_i_vegg(w):
                try:
                    _v, _m, _b, h, br = self._aapning_data(el)
                    aap.append((round(a0, 3), round(a1, 3), round(br, 3), round(h, 3)))
                except Exception:
                    pass
            return repr((np.round(m[:3, :], 4).tolist(), round(float(ak[2]), 4) if ak else None, round(float(self._vegg_hoyde(w)), 4),
                         (rs[0].get("b"), rs[0].get("h"), round(rs[1], 4), round(rs[2], 4)) if rs else None, sorted(aap)))
        except Exception:
            return ""

    def _bygg_stenderverk(self, w, cc=None):
        """Lager stenderverket på nytt for veggen. Returnerer berørte id-er."""
        berort = self._fjern_stenderverk(w)
        rs = self._rammesjikt(w)
        if rs is None:
            raise ValueError("Veggtypen har ikke noe sjikt med stendere (velg en type med bindingsverk)")
        r, y0, y1 = rs
        b = float(r["b"])
        cc = float(cc or r.get("cc") or 0.6)
        akse = self._vegg_akse(w)
        if akse is None:
            raise ValueError("Fant ikke veggaksen")
        L = float(akse[2])
        H = float(self._vegg_hoyde(w))
        if L < 3 * b or H < 4 * b:
            raise ValueError("Veggen er for liten til stenderverk")
        m = upl.get_local_placement(w.ObjectPlacement)
        s = self.skala
        O = m[:3, 3] * s
        X = m[:3, 0] / np.linalg.norm(m[:3, 0])
        Y = m[:3, 1] / np.linalg.norm(m[:3, 1])
        dy = y1 - y0
        ym = (y0 + y1) / 2
        ntopp = max(1, int(r.get("svill") or 2) - 1) if r.get("svill") else 1
        ztopp = H - ntopp * b  # underkant toppsvill

        deler = []  # (navn, predef, x0, x1, z0, z1)

        def ligg(navn, x0, x1, z0, h=b, predef="PLATE"):
            if x1 - x0 > 0.01:
                deler.append((navn, predef, x0, x1, z0, z0 + h))

        def staa(navn, xm, z0, z1):
            if z1 - z0 > 0.02:
                deler.append((navn, "STUD", xm - b / 2, xm + b / 2, z0, z1))

        # åpninger langs veggen: (a0, a1, brystning, topp, dør?)
        aap = []
        for el, a0, a1 in self._aapninger_i_vegg(w):
            try:
                _v, _mid, _bb, h, br = self._aapning_data(el)
            except Exception:
                continue
            dor = el.is_a("IfcDoor") or br < 0.05
            a0, a1 = max(0.0, a0 - KLARING), min(L, a1 + KLARING)
            aap.append((a0, a1, max(0.0, br - (0 if dor else KLARING)), min(ztopp - b, br + h + KLARING), dor))
        aap.sort()

        # bunnsvill, avbrutt i dører
        x = 0.0
        for a0, a1, br, tp, dor in aap:
            if dor:
                ligg("Bunnsvill", x, a0, 0.0)
                x = a1
        ligg("Bunnsvill", x, L, 0.0)
        for k in range(ntopp):
            ligg("Toppsvill", 0.0, L, ztopp + k * b)

        def i_aapning(xm):
            return any(a0 - b - 1e-6 < xm + b / 2 and xm - b / 2 < a1 + b + 1e-6 for a0, a1, *_ in aap)

        # stendere c/c fra veggstart, endestendere i begge ender
        pos = [b / 2]
        k = 1
        while k * cc < L - b:
            pos.append(k * cc)
            k += 1
        pos.append(L - b / 2)
        for xm in pos:
            if not i_aapning(xm):
                staa("Stender", xm, b, ztopp)
        for a0, a1, br, tp, dor in aap:
            zb = b if not dor else 0.0
            # karmstendere (hele høyden) og dobbeltstendere (bærer overliggeren)
            staa("Karmstender", a0 - 1.5 * b, b, ztopp)
            staa("Karmstender", a1 + 1.5 * b, b, ztopp)
            staa("Dobbeltstender", a0 - b / 2, zb if dor else b, tp)
            staa("Dobbeltstender", a1 + b / 2, zb if dor else b, tp)
            ok = min(tp + OVERLIGGER, ztopp)
            ligg("Overligger", a0 - b, a1 + b, tp, ok - tp, "LINTEL")
            if not dor and br > 2 * b:
                ligg("Losholt", a0, a1, br - b)
            # kortstendere over overliggeren og under losholtet, på c/c-rytmen
            kort = sorted({round(k_ * cc, 4) for k_ in range(0, int(L / cc) + 2) if a0 + b / 2 < k_ * cc < a1 - b / 2})
            for xm in kort:
                if ztopp - ok > 0.02:
                    staa("Kortstender", xm, ok, ztopp)
                if not dor and br > 2 * b:
                    staa("Kortstender", xm, b, br - b)

        def fn_bygg():
            beh = self._beholder(w)
            asm = API("root.create_entity", self.f, ifc_class="IfcElementAssembly", name="Stenderverk")
            try:
                asm.PredefinedType = "USERDEFINED"
                asm.ObjectType = "Stenderverk"
            except Exception:
                pass
            API("geometry.edit_object_placement", self.f, product=asm, matrix=np.eye(4), is_si=False)
            if beh:
                API("spatial.assign_container", self.f, relating_structure=beh, products=[asm])
            virke = r.get("virke") or "Konstruksjonsvirke C24"
            dim = f"{round(b * 1000)}×{round(dy * 1000)}"
            barn, lm, ant = [], 0.0, 0
            for navn, predef, x0, x1, z0, z1 in deler:
                if predef == "STUD":
                    sentrum = O + X * ((x0 + x1) / 2) + Y * ym + np.array([0.0, 0.0, z0])
                    item = self._boks_item(sentrum, X, Y, x1 - x0, dy, z1 - z0)
                    lengde = z1 - z0
                    ant += 1
                else:
                    sentrum = O + X * ((x0 + x1) / 2) + Y * ym + np.array([0.0, 0.0, z0])
                    item = self._boks_item(sentrum, X, Y, x1 - x0, dy, z1 - z0)
                    lengde = x1 - x0
                el = API("root.create_entity", self.f, ifc_class="IfcMember", name=navn)
                try:
                    el.PredefinedType = predef
                except Exception:
                    el.PredefinedType = "USERDEFINED"
                    el.ObjectType = navn
                API("geometry.assign_representation", self.f, product=el,
                    representation=self.f.createIfcShapeRepresentation(self.body, "Body", "SweptSolid", [item]))
                API("geometry.edit_object_placement", self.f, product=el, matrix=np.eye(4), is_si=False)
                self._sett_materiale(el, virke, "wood", (0.86, 0.72, 0.52))
                self._pset(el, "Qto_MemberBaseQuantities", {"Length": round(lengde, 4)})
                self._pset(el, "Pset_MemberCommon", {"Reference": f"{navn} {dim}"})
                barn.append(el)
                lm += lengde
            if barn:
                API("aggregate.assign_object", self.f, relating_object=asm, products=barn)
            self._pset(asm, PSET, {"Vegg": w.GlobalId, "Cc": cc, "Stendere": ant, "Lopemeter": round(lm, 2),
                                   "Dimensjon": dim, "Deler": len(barn)})
            return {asm.GlobalId} | {e.GlobalId for e in barn}
        berort |= fn_bygg()
        self._pset(w, PSET, {"Aktiv": True, "Cc": cc, "Signatur": self._stender_signatur(w)})
        return berort | {w.GlobalId}

    def stenderverk(self, ids, cc=None):
        """Legger stenderverk i veggene (eller bygger det på nytt med ny c/c)."""
        vegger = [self.f.by_guid(g) for g in (ids if isinstance(ids, (list, tuple)) else [ids])]
        vegger = [w for w in vegger if w.is_a("IfcWall")]
        if not vegger:
            raise ValueError("Velg en eller flere vegger")
        if cc is not None and not (0.3 <= float(cc) <= 1.2):
            raise ValueError("Stenderne må stå mellom 300 og 1200 mm fra hverandre")

        def fn():
            b, ant, feil = set(), 0, []
            for w in vegger:
                try:
                    b |= self._bygg_stenderverk(w, cc)
                    ant += 1
                except ValueError as e:
                    feil.append(str(e))
            if not ant:
                raise ValueError(feil[0] if feil else "Fant ingen vegger med stendersjikt")
            return {"vegger": ant}, b
        return self.kjor(fn)

    def fjern_stenderverk(self, ids):
        vegger = [self.f.by_guid(g) for g in (ids if isinstance(ids, (list, tuple)) else [ids])]

        def fn():
            b = set()
            for w in vegger:
                b |= self._fjern_stenderverk(w)
                if uel.get_pset(w, PSET):
                    self._pset(w, PSET, {"Aktiv": False})
                    b.add(w.GlobalId)
            if not b:
                raise ValueError("Veggen har ikke stenderverk")
            return {"fjernet": len(b)}, b
        return self.kjor(fn)

    def oppdater_stenderverk(self, berort):
        """Stenderverket bygges på nytt når veggen eller dørene/vinduene i den endres, og fjernes med veggen."""
        ut = set()
        if not berort:
            return ut
        for a in list(self.f.by_type("IfcElementAssembly")):
            g = (uel.get_pset(a, PSET) or {}).get("Vegg")
            if not g:
                continue
            try:
                self.f.by_guid(g)
            except RuntimeError:
                for rel in getattr(a, "IsDecomposedBy", []) or []:
                    for d in list(rel.RelatedObjects):
                        ut.add(d.GlobalId)
                        API("root.remove_product", self.f, product=d)
                ut.add(a.GlobalId)
                API("root.remove_product", self.f, product=a)
        vegger = set()
        for g in berort:
            try:
                el = self.f.by_guid(g)
            except RuntimeError:
                continue
            if el.is_a("IfcWall"):
                vegger.add(el)
            elif el.is_a("IfcDoor") or el.is_a("IfcWindow"):
                try:
                    vegger.add(self._aapning_data(el)[0])
                except Exception:
                    pass
        for w in vegger:
            d = uel.get_pset(w, PSET) or {}
            if d.get("Aktiv") and (d.get("Signatur") != self._stender_signatur(w) or not self._stenderverk_for(w)):
                try:
                    ut |= self._bygg_stenderverk(w, d.get("Cc"))
                except Exception:
                    ut |= self._fjern_stenderverk(w)
        return ut
