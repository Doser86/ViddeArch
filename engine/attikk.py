# Attikk (parapet) rundt flate tak: lav vegg langs takkanten med beslag på toppen. IFC: IfcWall PARAPET.
import numpy as np
import ifcopenshell.util.element as uel
import ifcopenshell.api
API = ifcopenshell.api.run


class Attikk:
    def _tak_topp_omriss(self, tak):
        from shapely.geometry import Polygon
        from shapely.ops import unary_union
        mh = self._mesh(tak)
        if not mh:
            raise ValueError("Fant ikke geometrien til taket")
        v, f = mh
        zt = float(v[:, 2].max())
        biter = []
        for t in f:
            p = v[t]
            n = np.cross(p[1] - p[0], p[2] - p[0])
            if np.linalg.norm(n) < 1e-12 or n[2] / np.linalg.norm(n) < 0.99:
                continue
            if abs(p[:, 2] - zt).max() > 0.05:
                continue
            q = Polygon(p[:, :2])
            if q.is_valid and q.area > 1e-9:
                biter.append(q)
        if not biter:
            raise ValueError("Attikk passer bare på flate tak")
        poly = unary_union(biter).buffer(1e-4, join_style=2).buffer(-1e-4, join_style=2)
        poly = max(getattr(poly, "geoms", [poly]), key=lambda g: g.area)
        from shapely.geometry import Polygon as Pg
        return Pg(poly.exterior), zt

    def attikk(self, tak_id, hoyde=0.4, tykkelse=0.2):
        """Attikk langs ytterkanten av et flatt tak. hoyde = over takflaten (regelverdi: minst 0,3 m for oppbrett av tekking)."""
        tak = self.f.by_guid(tak_id)
        if not tak.is_a("IfcRoof"):
            raise ValueError("Velg et tak")
        hoyde, tykkelse = float(hoyde), float(tykkelse)
        if not (0.15 <= hoyde <= 2.0):
            raise ValueError("Attikken må være mellom 150 og 2000 mm over taket")
        if not (0.05 <= tykkelse <= 0.6):
            raise ValueError("Attikken må være mellom 50 og 600 mm tykk")
        ytre, zt = self._tak_topp_omriss(tak)
        ring = ytre.difference(ytre.buffer(-tykkelse, join_style=2))
        if ring.is_empty:
            raise ValueError("Taket er for lite for attikken")
        beslag = ytre.buffer(0.03, join_style=2).difference(ytre.buffer(-tykkelse - 0.03, join_style=2))
        P = self.tilp
        beh = self._beholder(tak)

        def fn():
            berort = set(self._fjern_attikk(tak))
            sb = self._sb()
            items = []

            def flate(poly, z0, z1):
                for g in getattr(poly, "geoms", [poly]):
                    ut = [(P(x), P(y)) for x, y in list(g.exterior.coords)[:-1]]
                    hull = [sb.polyline([(P(x), P(y)) for x, y in list(h.coords)[:-1]], closed=True) for h in g.interiors]
                    it = sb.extrude(sb.profile(sb.polyline(ut, closed=True), inner_curves=hull), magnitude=P(z1 - z0), position=(0.0, 0.0, P(z0)))
                    items.append(it)
                    yield it
            list(flate(ring, zt, zt + hoyde - 0.01))
            bes = list(flate(beslag, zt + hoyde - 0.01, zt + hoyde))
            el = API("root.create_entity", self.f, ifc_class="IfcWall", name="Attikk", predefined_type="PARAPET")
            API("geometry.assign_representation", self.f, product=el, representation=sb.get_representation(self.body, items))
            API("geometry.edit_object_placement", self.f, product=el, matrix=np.eye(4), is_si=False)
            if beh:
                API("spatial.assign_container", self.f, relating_structure=beh, products=[el])
            self._sett_materiale(el, "Attikk (bindingsverk med kledning)", "wood", (0.9, 0.9, 0.88))
            stil = self._overflatestil("Beslag aluminium", (0.55, 0.57, 0.6))
            for it in bes:
                try:
                    API("style.assign_item_style", self.f, item=it, style=stil)
                except Exception:
                    pass
            self._pset(el, "Pset_WallCommon", {"IsExternal": True})
            self._pset(el, "ViddeArch_Attikk", {"Tak": tak.GlobalId, "Hoyde": hoyde, "Tykkelse": tykkelse})
            return {"id": el.GlobalId, "lengde": round(float(ytre.length), 2)}, berort | {el.GlobalId, tak.GlobalId}
        return self.kjor(fn)

    def _attikk_for(self, g):
        return [w for w in self.f.by_type("IfcWall") if (uel.get_pset(w, "ViddeArch_Attikk") or {}).get("Tak") == g]

    def _fjern_attikk(self, tak):
        b = []
        for w in self._attikk_for(tak.GlobalId):
            b.append(w.GlobalId)
            API("root.remove_product", self.f, product=w)
        return b

    def attikk_data(self, tak):
        w = self._attikk_for(tak.GlobalId)
        if not w:
            return None
        d = uel.get_pset(w[0], "ViddeArch_Attikk") or {}
        return {"hoyde": float(d.get("Hoyde", 0.4)), "tykkelse": float(d.get("Tykkelse", 0.2))}

    def fjern_attikk(self, tak_id):
        tak = self.f.by_guid(tak_id)

        def fn():
            b = self._fjern_attikk(tak)
            if not b:
                raise ValueError("Taket har ingen attikk")
            return {"fjernet": len(b)}, set(b) | {tak.GlobalId}
        return self.kjor(fn)
