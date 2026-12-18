# Fundament under vegger: ringmur (IfcWall SOLIDWALL) og såle (IfcFooting STRIP_FOOTING), som vanlig i Norge.
# Ringmuren følger ytterkanten av veggene og går ned til fundamentdybden under terreng; sålen ligger sentrert under.
import numpy as np
import ifcopenshell.util.element as uel
import ifcopenshell.api
API = ifcopenshell.api.run


class Fundament:
    def _veggfot(self, vegger):
        from shapely.geometry import Polygon
        from shapely.ops import unary_union
        import ifcopenshell.geom
        st = ifcopenshell.geom.settings()
        st.set("use-world-coords", True)
        st.set("disable-opening-subtractions", True)  # dørene skal ikke bryte fundamentet
        biter, zmin = [], None
        for w in vegger:
            try:
                sh = ifcopenshell.geom.create_shape(st, w)
            except Exception:
                continue
            v = np.asarray(sh.geometry.verts, float).reshape(-1, 3)
            f = np.asarray(sh.geometry.faces, int).reshape(-1, 3)
            if not len(f):
                continue
            z0 = float(v[:, 2].min())
            zmin = z0 if zmin is None else min(zmin, z0)
            for t in f:
                p = v[t]
                if abs(p[:, 2] - z0).max() < 1e-3:
                    q = Polygon(p[:, :2])
                    if q.is_valid and q.area > 1e-9:
                        biter.append(q)
        if not biter:
            raise ValueError("Velg veggene fundamentet skal stå under")
        return unary_union(biter).buffer(0.003, join_style=2).buffer(-0.003, join_style=2), zmin

    def fundament(self, vegg_ids, ringmur=0.25, dybde=0.8, saale_b=0.5, saale_h=0.2, materiale="lettklinker"):
        """Ringmur og såle under veggene. dybde = underkant ringmur under terreng (m). ringmur = tykkelse (0 = bare såle).
        Lukket omkrets: ringmuren følger ytterkanten. Åpne vegger: ringmuren følger veggene."""
        vegger = [self.f.by_guid(g) for g in vegg_ids]
        if not vegger or any(not w.is_a("IfcWall") for w in vegger):
            raise ValueError("Velg veggene fundamentet skal stå under")
        ringmur, dybde, saale_b, saale_h = float(ringmur), float(dybde), float(saale_b), float(saale_h)
        if not (0 <= ringmur <= 0.6):
            raise ValueError("Ringmuren må være mellom 0 og 600 mm tykk")
        if not (0.2 <= dybde <= 3.0):
            raise ValueError("Fundamentdybden må være mellom 200 og 3000 mm under terreng")
        if saale_b < max(ringmur, 0.15) or saale_h < 0.1:
            raise ValueError("Sålen må være minst like bred som ringmuren og minst 100 mm høy")
        from shapely.geometry import Polygon
        fot, ztopp = self._veggfot(vegger)
        info = self.prosjektinfo() if hasattr(self, "prosjektinfo") else {}
        terreng = float((info or {}).get("terreng") or 0.0)
        zbunn = terreng - dybde
        if ztopp - zbunn < 0.3:
            raise ValueError("Veggene står for lavt for et fundament med denne dybden")
        deler = list(getattr(fot, "geoms", [fot]))
        lukket = [g for g in deler if len(g.interiors) > 0]
        if lukket:
            ytre = Polygon(max(lukket, key=lambda g: g.area).exterior)
            t = ringmur if ringmur > 0 else min(saale_b, 0.3)
            mur = ytre.difference(ytre.buffer(-t, join_style=2))
            s1, s2 = (saale_b - t) / 2, t + (saale_b - t) / 2
            saale = ytre.buffer(s1, join_style=2).difference(ytre.buffer(-s2, join_style=2))
        else:
            mur = fot
            saale = fot.buffer(max(0.0, (saale_b - ringmur) / 2), join_style=2)
        P = self.tilp
        e = self._beholder(vegger[0])

        def lag(klasse, navn, poly, z0, z1, pt, mat, farge):
            sb = self._sb()
            items = []
            for g in getattr(poly, "geoms", [poly]):
                if g.area < 1e-6:
                    continue
                ytre_ = [(P(x), P(y)) for x, y in list(g.exterior.coords)[:-1]]
                hull = [[(P(x), P(y)) for x, y in list(h.coords)[:-1]] for h in g.interiors]
                prof = sb.profile(sb.polyline(ytre_, closed=True), inner_curves=[sb.polyline(h, closed=True) for h in hull])
                items.append(sb.extrude(prof, magnitude=P(z1 - z0), position=(0.0, 0.0, P(z0))))
            el = API("root.create_entity", self.f, ifc_class=klasse, name=navn, predefined_type=pt)
            API("geometry.assign_representation", self.f, product=el, representation=sb.get_representation(self.body, items))
            API("geometry.edit_object_placement", self.f, product=el, matrix=np.eye(4), is_si=False)
            if e:
                API("spatial.assign_container", self.f, relating_structure=e, products=[el])
            self._sett_materiale(el, mat, "concrete", farge)
            return el

        def fn():
            ut = []
            if ringmur > 0:
                m = {"lettklinker": ("Lettklinkerblokk (ringmur)", (0.66, 0.64, 0.6)), "betong": ("Betong B35 (ringmur)", (0.72, 0.72, 0.72))}.get(materiale, ("Lettklinkerblokk (ringmur)", (0.66, 0.64, 0.6)))
                rm = lag("IfcWall", "Ringmur", mur, zbunn, ztopp, "SOLIDWALL", m[0], m[1])
                self._pset(rm, "Pset_WallCommon", {"IsExternal": True, "LoadBearing": True})
                self._pset(rm, "ViddeArch_Fundament", {"Art": "ringmur", "Dybde": dybde, "Lengde": round(float(mur.area) / t if lukket else float(mur.area) / max(ringmur, 0.01), 3)})
                ut.append(rm)
            sa = lag("IfcFooting", "Såle", saale, zbunn - saale_h, zbunn, "STRIP_FOOTING", "Betong B30 (såle)", (0.7, 0.7, 0.7))
            self._pset(sa, "Pset_FootingCommon", {"LoadBearing": True})
            self._pset(sa, "ViddeArch_Fundament", {"Art": "saale", "Dybde": dybde, "Lengde": round(float(saale.area) / saale_b, 3)})
            ut.append(sa)
            lengde = round(float(saale.area) / saale_b, 2)  # løpemeter såle
            return {"ids": [x.GlobalId for x in ut], "lengde": lengde, "bunn": round(zbunn - saale_h, 3)}, {x.GlobalId for x in ut}
        return self.kjor(fn)
