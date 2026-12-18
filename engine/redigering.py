# ViddeArch – redigering som i ArchiCAD: del vegg, strekk endepunkt, forskyv parallelt, snu retning,
# bytt referanselinje på tegnet vegg, juster høyde til etasjen og gruppering.
# Copyright (C) 2026 Høve Automasjon & Design. GPL-3.0-or-later.
import numpy as np
import ifcopenshell.api
import ifcopenshell.util.element as uel
import ifcopenshell.util.placement as upl

API = ifcopenshell.api.run


class Redigering:
    def _bygg_vegg(self, w, p1, p2, kote):
        L = float(np.linalg.norm(np.array(p2) - np.array(p1)))
        if L < 0.01:
            raise ValueError("Veggen blir for kort")
        H = self._vegg_hoyde(w)
        self._plasser_vegg(w, p1, p2, kote)
        self._sett_akselengde(w, L)
        API("geometry.regenerate_wall_representation", self.f, wall=w, length=L, height=float(H))

    def _apninger(self, w):
        """Åpningene i veggen med posisjonen langs veggen (meter fra start)."""
        ut = []
        m = upl.get_local_placement(w.ObjectPlacement)
        o = m[:3, 3] * self.skala
        u = m[:3, 0]
        for rel in getattr(w, "HasOpenings", []) or []:
            op = rel.RelatedOpeningElement
            mo = upl.get_local_placement(op.ObjectPlacement)
            x = float((mo[:3, 3] * self.skala - o) @ u)
            ut.append((rel, op, x, mo.copy()))
        return ut

    def del_vegg(self, gid, punkt):
        """Deler veggen i to ved punktet. Dører og vinduer blir med den delen de sitter i."""
        w = self.f.by_guid(gid)
        a = self._vegg_akse(w)
        if not a:
            raise ValueError("Bare vegger med akse kan deles")
        p1, p2 = np.array(a[0][:2]), np.array(a[1][:2])
        kote = float(a[0][2])
        d = p2 - p1
        L = float(np.linalg.norm(d))
        u = d / L
        s = float(np.clip((np.array(punkt[:2]) - p1) @ u, 0.05, L - 0.05))
        x = p1 + u * s

        def fn():
            apn = self._apninger(w)
            ny = API("root.copy_class", self.f, product=w)
            # kopien deler type og materiale, men trenger egen plassering og form
            ny.ObjectPlacement = None
            for rel in list(getattr(ny, "HasOpenings", []) or []):
                pass
            beh = self._beholder(w)
            if beh is not None:
                API("spatial.assign_container", self.f, relating_structure=beh, products=[ny])
            self._kopier_vegg_form(w, ny)
            self._bygg_vegg(w, p1, x, kote)
            self._bygg_vegg(ny, x, p2, kote)
            # åpninger etter delingspunktet flyttes til den nye veggen, med samme plass i rommet
            for rel, op, xo, mo in apn:
                if xo >= s:
                    rel.RelatingBuildingElement = ny
                    API("geometry.edit_object_placement", self.f, product=op, matrix=mo, is_si=False)
            berort = {w.GlobalId, ny.GlobalId} | self._koble_hjorner(w) | self._koble_hjorner(ny)
            return {"id": gid, "ny": ny.GlobalId}, berort
        return self.kjor(fn)

    def _kopier_vegg_form(self, w, ny):
        """Gir den nye veggen samme materialbruk (lagoppbygging og referanselinje) som originalen."""
        for rel in w.HasAssociations or []:
            if rel.is_a("IfcRelAssociatesMaterial") and rel.RelatingMaterial.is_a("IfcMaterialLayerSetUsage"):
                u = rel.RelatingMaterial
                har = uel.get_material(ny, should_skip_usage=False)
                if har is None or not har.is_a("IfcMaterialLayerSetUsage"):
                    API("material.assign_material", self.f, products=[ny], type="IfcMaterialLayerSetUsage", material=u.ForLayerSet)
                nu = uel.get_material(ny, should_skip_usage=False)
                if nu is not None and nu.is_a("IfcMaterialLayerSetUsage"):
                    nu.OffsetFromReferenceLine = u.OffsetFromReferenceLine
                    nu.DirectionSense = u.DirectionSense
        # aksen må finnes for at regenereringen skal gi riktig lengde
        import ifcopenshell.util.representation as urep
        if not urep.get_representation(ny, "Plan", "Axis", "GRAPH_VIEW"):
            sb = self._sb()
            ctx = next((c for c in self.f.by_type("IfcGeometricRepresentationSubContext") if c.ContextIdentifier == "Axis"), None)
            if ctx is not None:
                rep = sb.get_representation(ctx, [sb.polyline([(0.0, 0.0), (1.0, 0.0)])])
                API("geometry.assign_representation", self.f, product=ny, representation=rep)

    def strekk_vegg(self, gid, ende, punkt):
        """Flytter start- eller sluttpunktet på veggen til punktet (strekk)."""
        w = self.f.by_guid(gid)
        a = self._vegg_akse(w)
        p1, p2 = np.array(a[0][:2]), np.array(a[1][:2])
        if ende == "start":
            p1 = np.array(punkt[:2], float)
        else:
            p2 = np.array(punkt[:2], float)

        def fn():
            apn = self._apninger(w)
            self._bygg_vegg(w, p1, p2, float(a[0][2]))
            for rel, op, xo, mo in apn:
                API("geometry.edit_object_placement", self.f, product=op, matrix=mo, is_si=False)
            return {"id": gid}, {gid} | self._koble_hjorner(w)
        return self.kjor(fn)

    def forskyv(self, ids, avstand, kopi=False):
        """Forskyver vegger (og andre deler) vinkelrett på egen retning – positiv avstand mot venstre side av veggen."""
        flytt = []
        ut0, berort0 = {}, set()
        rest = []
        for gid in ids:
            el = self.f.by_guid(gid)
            r = self._forskyv_2d(el, float(avstand), kopi)
            if r is not None:
                ut0, berort0 = r[0], berort0 | set(r[1])
            else:
                rest.append(gid)
        ids = rest
        for gid in ids:
            el = self.f.by_guid(gid)
            m = upl.get_local_placement(el.ObjectPlacement)
            n = np.array([-m[1][0], m[0][0]])
            flytt.append((gid, n * float(avstand)))
        ut, berort = ut0, set(berort0)
        for gid, v in flytt:
            r, b = (self.kopier if kopi else self.flytt)([gid], float(v[0]), float(v[1]))
            ut, berort = r, berort | set(b)
        return ut, berort

    def _forskyv_2d(self, el, avstand, kopi):
        """Parallell forskyvning av 2D-linjer (som ArchiCADs Offset): åpne linjer forskyves mot venstre (positiv avstand),
        skravurer og skyer vokser (positiv) eller krymper (negativ). Andre deler: None."""
        if not el.is_a("IfcAnnotation"):
            return None
        d = uel.get_pset(el, "ViddeArch_Annotasjon") or {}
        art = d.get("Art")
        if art not in ("linje", "skravur", "sky") or not d.get("Punkter"):
            return None
        from shapely.geometry import LineString, Polygon
        pts = [tuple(map(float, q.split(","))) for q in d["Punkter"].split(";") if q]
        if art == "linje":
            g = LineString(pts).offset_curve(avstand, join_style=2)
            ny = [tuple(c) for c in g.coords] if not g.is_empty else None
        else:
            g = Polygon(pts).buffer(avstand, join_style=2)
            g = max(getattr(g, "geoms", [g]), key=lambda x: x.area) if not g.is_empty else None
            ny = [tuple(c) for c in g.exterior.coords][:-1] if g is not None else None
        if not ny or len(ny) < 2:
            raise ValueError("Forskyvningen er for stor for denne formen")

        def fn():
            mal = el
            if kopi:
                r, _b = self.kopier([el.GlobalId], 0.0, 0.0)
                nye = r.get("nye") or r.get("ids") or []
                mal = self.f.by_guid(nye[0]) if nye else el
            self._pset(mal, "ViddeArch_Annotasjon", {"Punkter": ";".join(f"{x:.4f},{y:.4f}" for x, y in ny)})
            return {"id": mal.GlobalId, "nye": [mal.GlobalId] if kopi else []}, {mal.GlobalId}
        return self.kjor(fn)

    def snu_vegg(self, ids):
        """Snur veggens retning: start og slutt bytter plass, lagene speiles (ytterkant bytter side)."""
        def fn():
            berort = set()
            for gid in ids:
                w = self.f.by_guid(gid)
                a = self._vegg_akse(w)
                if not a:
                    continue
                apn = self._apninger(w)
                u = uel.get_material(w, should_skip_usage=False)
                T = 0.0
                if u is not None and u.is_a("IfcMaterialLayerSetUsage"):
                    T = sum(l.LayerThickness or 0 for l in u.ForLayerSet.MaterialLayers)
                    off = u.OffsetFromReferenceLine or 0
                    # samme fotavtrykk: ny offset = -(T + off)
                    u.OffsetFromReferenceLine = -(T + off)
                self._bygg_vegg(w, a[1][:2], a[0][:2], float(a[0][2]))
                for rel, op, xo, mo in apn:
                    API("geometry.edit_object_placement", self.f, product=op, matrix=mo, is_si=False)
                berort |= {gid} | self._koble_hjorner(w)
            return {"antall": len(berort)}, berort
        return self.kjor(fn)

    def bytt_referanselinje(self, ids, ref):
        """Endrer referanselinjen på tegnede vegger uten å flytte veggkroppen: aksen flyttes i stedet."""
        def fn():
            berort = set()
            for gid in ids:
                w = self.f.by_guid(gid)
                u = uel.get_material(w, should_skip_usage=False)
                a = self._vegg_akse(w)
                if u is None or not u.is_a("IfcMaterialLayerSetUsage") or not a:
                    continue
                T = sum(l.LayerThickness or 0 for l in u.ForLayerSet.MaterialLayers)
                gammel = u.OffsetFromReferenceLine or 0
                ny = {"ute": 0.0, "senter": -T / 2, "inne": -T}[ref]
                # veggkroppen ligger fra y=offset til y=offset+T; flytt aksen så kroppen står i ro
                dy = self.tilm(gammel - ny)
                m = upl.get_local_placement(w.ObjectPlacement)
                n = np.array([-m[1][0], m[0][0]])
                p1, p2 = np.array(a[0][:2]) + n * dy, np.array(a[1][:2]) + n * dy
                u.OffsetFromReferenceLine = ny
                apn = self._apninger(w)
                self._bygg_vegg(w, p1, p2, float(a[0][2]))
                for rel, op, xo, mo in apn:
                    API("geometry.edit_object_placement", self.f, product=op, matrix=mo, is_si=False)
                berort |= {gid} | self._koble_hjorner(w)
            return {"antall": len(berort)}, berort
        return self.kjor(fn)

    def grupper(self, ids, navn="Gruppe"):
        def fn():
            g = API("root.create_entity", self.f, ifc_class="IfcGroup", name=navn)
            API("group.assign_group", self.f, products=[self.f.by_guid(i) for i in ids], group=g)
            return {"id": g.GlobalId}, set()
        return self.kjor(fn)[0]

    def opphev_gruppe(self, ids):
        def fn():
            n = 0
            for gid in ids:
                for rel in list(getattr(self.f.by_guid(gid), "HasAssignments", []) or []):
                    if rel.is_a("IfcRelAssignsToGroup"):
                        API("group.remove_group", self.f, group=rel.RelatingGroup)
                        n += 1
            return {"antall": n}, set()
        return self.kjor(fn)[0]

    def gruppe_av(self, gid):
        """Alle deler i samme gruppe som delen (for å velge hele gruppen med ett klikk)."""
        for rel in getattr(self.f.by_guid(gid), "HasAssignments", []) or []:
            if rel.is_a("IfcRelAssignsToGroup"):
                return {"ids": [x.GlobalId for x in rel.RelatedObjects if hasattr(x, "GlobalId")]}
        return {"ids": [gid]}
