# Balkong/terrasse: dekke utenfor fasaden med rekkverk langs de frie kantene (kantene som ikke ligger mot en vegg).
import numpy as np
import ifcopenshell.util.element as uel
import ifcopenshell.api
API = ifcopenshell.api.run


class Balkong:
    def balkong(self, punkter, etasje_id, tykkelse=0.2, senk=0.02, hoyde=1.0, fylling="glass", materiale="stål"):
        """Balkong over omrisset: toppen senk under etasjens gulv (vann skal ikke renne inn), rekkverk langs frie kanter.
        hoyde = rekkverkshøyde (TEK17: minst 1,0 m der fallhøyden er over 2 m)."""
        from shapely.geometry import Polygon, LineString, Point
        punkter = self._sjekk_omriss(punkter, "Balkongen", 0.5)
        tykkelse, senk, hoyde = float(tykkelse), float(senk), float(hoyde)
        if not (0.05 <= tykkelse <= 0.6):
            raise ValueError("Balkongen må være mellom 50 og 600 mm tykk")
        if not (0 <= senk <= 0.3):
            raise ValueError("Balkongen kan ligge mellom 0 og 300 mm under gulvet")
        if fylling not in ("glass", "spiler", "ingen", "uten"):
            raise ValueError("Ukjent fylling for rekkverket")
        e, kote, eh = self._etasje_info(etasje_id)
        poly = Polygon(punkter)
        if not poly.exterior.is_ccw:
            punkter = punkter[::-1]
            poly = Polygon(punkter)
        try:
            vegger = self._veggomriss(e)
        except Exception:
            vegger = None
        n = len(punkter)
        fri = []
        for i in range(n):
            a, b = punkter[i], punkter[(i + 1) % n]
            m = Point((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            fri.append(not (vegger is not None and not vegger.is_empty and vegger.distance(m) < 0.12))
        # sammenhengende frie kanter blir ett rekkverk hver
        lop = []
        if all(fri):
            lop.append([tuple(p) for p in punkter] + [tuple(punkter[0])])
        elif any(fri):
            start = next(i for i in range(n) if not fri[i])
            cur = []
            for k in range(1, n + 1):
                i = (start + k) % n
                if fri[i]:
                    if not cur:
                        cur = [tuple(punkter[i])]
                    cur.append(tuple(punkter[(i + 1) % n]))
                elif cur:
                    lop.append(cur)
                    cur = []
            if cur:
                lop.append(cur)
        if fylling == "uten":
            lop = []  # uten rekkverk (f.eks. terrasse på bakken)
        P = self.tilp

        def fn():
            s = API("root.create_entity", self.f, ifc_class="IfcSlab", name="Balkong", predefined_type="FLOOR")
            ox, oy = punkter[0]
            rep = API("geometry.add_slab_representation", self.f, context=self.body, depth=tykkelse, polyline=[(x - ox, y - oy) for x, y in punkter])  # meter (API regner om)
            API("geometry.assign_representation", self.f, product=s, representation=rep)
            m = np.eye(4)
            m[0][3], m[1][3], m[2][3] = P(ox), P(oy), P(kote - senk - tykkelse)
            API("geometry.edit_object_placement", self.f, product=s, matrix=m, is_si=False)
            API("spatial.assign_container", self.f, relating_structure=e, products=[s])
            self._sett_materiale(s, "Betong B35 (balkong)", "concrete", (0.74, 0.74, 0.72))
            self._pset(s, "Pset_SlabCommon", {"IsExternal": True, "LoadBearing": True})
            self._pset(s, "ViddeArch_Balkong", {"Senk": senk, "Hoyde": hoyde, "Fylling": fylling})
            berort = {s.GlobalId}
            rekk = []
            for pts in lop:
                lin = LineString(pts)
                inn = lin.offset_curve(0.05, join_style=2)  # 50 mm inn fra kanten (venstre side = inn når omrisset går mot klokka)
                q = [list(c) for c in inn.coords] if not inn.is_empty else [list(c) for c in pts]
                if len(q) < 2:
                    continue
                if q[0] != q[-1]:
                    # endene mot veggen trekkes 60 mm fra veggflaten (stolpen skal ikke inn i veggen)
                    for i0, i1 in ((0, 1), (-1, -2)):
                        a_, b_ = np.array(q[i0], float), np.array(q[i1], float)
                        L = float(np.linalg.norm(b_ - a_))
                        if L > 0.15:
                            q[i0] = list(a_ + (b_ - a_) / L * 0.06)
                r, b2 = self.rekkverk(q, etasje_id, hoyde, fylling, materiale)
                el = self.f.by_guid(r["id"])
                # rekkverket står på balkongen, ikke på gulvet inne
                if senk:
                    mm = np.array(__import__("ifcopenshell.util.placement", fromlist=["x"]).get_local_placement(el.ObjectPlacement), float)
                    mm[2][3] -= P(senk)
                    API("geometry.edit_object_placement", self.f, product=el, matrix=mm, is_si=False)
                self._pset(el, "ViddeArch_Balkong", {"Balkong": s.GlobalId})
                rekk.append(el.GlobalId)
                berort |= set(b2)
            return {"id": s.GlobalId, "rekkverk": rekk, "frie": sum(fri)}, berort
        return self.kjor(fn)
