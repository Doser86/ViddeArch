"""Hjørnevindu: to glassfelt som møtes i hjørnet mellom to vegger, uten post (stumpe glass), som i ArchiCAD.
Veggene åpnes helt ut i hjørnet. Karmen går på tre sider av hvert felt; i hjørnet møtes glassene."""
import math
import numpy as np
import ifcopenshell.api
import ifcopenshell.util.element as uel
import ifcopenshell.util.placement as upl

API = ifcopenshell.api.run


class Hjornevindu:
    def _hjorne(self, w1, w2):
        """Hjørnet mellom to rette vegger: hjørnepunktet på aksene og hvilken ende av hver vegg som ligger der."""
        a1, a2 = self._vegg_akse(w1), self._vegg_akse(w2)
        P1, Q1 = np.array(a1[0][:2], float), np.array(a1[1][:2], float)
        P2, Q2 = np.array(a2[0][:2], float), np.array(a2[1][:2], float)
        d1, d2 = Q1 - P1, Q2 - P2
        k = d1[0] * d2[1] - d1[1] * d2[0]
        if abs(k) < 1e-9 * np.linalg.norm(d1) * np.linalg.norm(d2):
            raise ValueError("Veggene er parallelle og danner ikke noe hjørne")
        t = ((P2[0] - P1[0]) * d2[1] - (P2[1] - P1[1]) * d2[0]) / k
        C = P1 + t * d1
        e1 = "slutt" if np.linalg.norm(Q1 - C) < np.linalg.norm(P1 - C) else "start"
        e2 = "slutt" if np.linalg.norm(Q2 - C) < np.linalg.norm(P2 - C) else "start"
        if min(np.linalg.norm(Q1 - C), np.linalg.norm(P1 - C)) > 0.5 or min(np.linalg.norm(Q2 - C), np.linalg.norm(P2 - C)) > 0.5:
            raise ValueError("Veggene møtes ikke i et hjørne – endene må ligge i hjørnet")
        return C, e1, e2, a1, a2

    def hjornevindu(self, id1, id2, bredde1, bredde2, hoyde, brystning, plassering="senter"):
        """bredde1/bredde2: glassfeltets lengde langs hver vegg, målt fra der glassene møtes i hjørnet (meter)."""
        try:
            w1, w2 = self.f.by_guid(id1), self.f.by_guid(id2)
        except RuntimeError:
            raise ValueError("Veggen finnes ikke i prosjektet lenger") from None
        if id1 == id2 or not w1.is_a("IfcWall") or not w2.is_a("IfcWall") or uel.get_pset(w1, "ViddeArch_Bue") or uel.get_pset(w2, "ViddeArch_Bue"):
            raise ValueError("Hjørnevindu settes mellom to rette vegger som møtes i et hjørne")
        if self._beholder(w1) != self._beholder(w2):
            raise ValueError("Veggene må stå i samme etasje")
        b1, b2, h, br = float(bredde1), float(bredde2), float(hoyde), float(brystning)
        if min(b1, b2) < 0.3 or h < 0.3:
            raise ValueError("Hjørnevinduet er for lite (minst 300 mm hver vei)")
        C, e1, e2, a1, a2 = self._hjorne(w1, w2)
        for w in (w1, w2):
            vh = self._vegg_hoyde(w)
            if vh and br + h > vh + 1e-6:
                raise ValueError("Vinduet går over toppen av veggen – senk høyden eller brystningen")
        fd, ft, gt = 0.10, 0.06, 0.024  # karmdybde, karmbredde, glasstykkelse

        def ramme(w, a):
            vm = upl.get_local_placement(w.ObjectPlacement).copy()
            s = 1.0 / self.tilp(1.0)
            o = vm[:3, 3] * s
            u, n = vm[:3, 0] / np.linalg.norm(vm[:3, 0]), vm[:3, 1] / np.linalg.norm(vm[:3, 1])
            T = a[3] or 0.2
            y0 = self._vegg_y0(w)
            yg = {"utvendig": y0 + 0.05 + fd / 2, "innvendig": y0 + T - fd / 2}.get(plassering, y0 + T / 2)
            return vm, o, u[:2], n[:2], T, y0, yg
        R1, R2 = ramme(w1, a1), ramme(w2, a2)
        # der glassplanene møtes (i verden)
        p1 = R1[1][:2] + R1[3] * R1[6]
        p2 = R2[1][:2] + R2[3] * R2[6]
        M = np.array([[R1[2][0], -R2[2][0]], [R1[2][1], -R2[2][1]]])
        try:
            t1, t2 = np.linalg.solve(M, p2 - p1)
        except np.linalg.LinAlgError:
            raise ValueError("Veggene er parallelle og danner ikke noe hjørne") from None

        def lag(w, a, R, e, t_m, b, annen_T, forlenge, forlenge_glass):
            vm, o, u, n, T, y0, yg = R
            L = a[2]
            if e == "slutt":
                x0, x1 = t_m - b, t_m + forlenge
                if x0 < 0.05:
                    raise ValueError("Vinduet er for bredt for veggen")
                ap0, ap1 = x0, L + annen_T + 0.1
                frame_x = (x0, t_m + forlenge)
            else:
                x0, x1 = t_m - forlenge, t_m + b
                if x1 > L - 0.05:
                    raise ValueError("Vinduet er for bredt for veggen")
                ap0, ap1 = -annen_T - 0.1, x1
                frame_x = (t_m - forlenge, x1)
            from ifcopenshell.util.shape_builder import ShapeBuilder, V
            sb = ShapeBuilder(self.f)
            P = self.tilp
            # åpningen går helt ut gjennom hjørnet
            ap = API("root.create_entity", self.f, ifc_class="IfcOpeningElement", name="Åpning hjørnevindu")
            marg = 0.05
            prof = sb.rectangle(size=(P(ap1 - ap0), P(T + 2 * marg)))
            API("geometry.assign_representation", self.f, product=ap, representation=sb.get_representation(self.body, [sb.extrude(prof, magnitude=P(h))]))
            lok = np.eye(4)
            lok[0][3], lok[1][3], lok[2][3] = P(ap0), P(y0 - marg), P(br)
            API("geometry.edit_object_placement", self.f, product=ap, matrix=vm @ lok, is_si=False)
            API("feature.add_feature", self.f, feature=ap, element=w)
            # vinduet: karm på tre sider, glasset helt fram til hjørnet
            el = API("root.create_entity", self.f, ifc_class="IfcWindow", name="Hjørnevindu")
            if hasattr(el, "PredefinedType"):
                el.PredefinedType = "WINDOW"
            if hasattr(el, "PartitioningType"):
                el.PartitioningType = "SINGLE_PANEL"
            fx0, fx1 = frame_x[0] - x0, frame_x[1] - x0
            items = []

            def boks(xa, xb, ya, yb, za, zb):
                pr = sb.rectangle(size=(P(xb - xa), P(yb - ya)), position=(P(xa), P(ya)))
                items.append(sb.extrude(pr, magnitude=P(zb - za), position=V(0.0, 0.0, P(za))))
            ya, yb = -fd / 2, fd / 2
            boks(fx0, fx1, ya, yb, 0, ft)                     # bunnkarm
            boks(fx0, fx1, ya, yb, h - ft, h)                 # toppkarm
            ende = fx0 if e == "slutt" else fx1 - ft          # sidekarm bortenfor hjørnet
            boks(ende, ende + ft, ya, yb, ft, h - ft)
            # glasset stopper (eller dekker) møtepunktet med sin egen forlengelse, karmen med karmens
            if e == "slutt":
                gx0, gx1 = ft, (t_m + forlenge_glass) - x0
            else:
                gx0, gx1 = (t_m - forlenge_glass) - x0, fx1 - ft
            boks(gx0, gx1, -gt / 2, gt / 2, ft, h - ft)       # glass, stumpt mot glasset i den andre veggen
            rep_ = sb.get_representation(self.body, items)
            try:
                self._stil_aapning(rep_, False)
            except Exception:
                pass
            API("geometry.assign_representation", self.f, product=el, representation=rep_)
            el.OverallWidth, el.OverallHeight = P(x1 - x0), P(h)
            lok = np.eye(4)
            lok[0][3], lok[1][3], lok[2][3] = P(x0), P(yg), P(br)
            API("geometry.edit_object_placement", self.f, product=el, matrix=vm @ lok, is_si=False)
            API("feature.add_filling", self.f, opening=ap, element=el)
            ute = bool((uel.get_pset(w, "Pset_WallCommon") or {}).get("IsExternal"))
            self._pset(el, "Pset_WindowCommon", {"IsExternal": ute})
            beh = self._beholder(w)
            if beh:
                API("spatial.assign_container", self.f, relating_structure=beh, products=[el])
            return el

        def fn():
            # det første feltet får glasset forbi møtepunktet (dekker hjørnet), det andre stopper ved glasset
            v1 = lag(w1, a1, R1, e1, t1, b1, R2[4], fd / 2, gt / 2)
            v2 = lag(w2, a2, R2, e2, t2, b2, R1[4], -fd / 2, -gt / 2)
            for x, y in ((v1, v2), (v2, v1)):
                self._pset(x, "ViddeArch_Aapning", {"Plassering": plassering, "Hjornevindu": y.GlobalId})
            return {"id": v1.GlobalId, "ider": [v1.GlobalId, v2.GlobalId]}, {v1.GlobalId, v2.GlobalId, w1.GlobalId, w2.GlobalId}
        return self.kjor(fn)
