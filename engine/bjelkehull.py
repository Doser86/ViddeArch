"""Hull i bjelker (gjennomføringer for rør og kanaler): IfcOpeningElement på tvers gjennom bjelken, rundt eller firkantet.
Bare den geometriske kontrollen gjøres her (hullet må ligge inne i profilet); kapasiteten hører til den konstruktive kontrollen."""
import numpy as np
import ifcopenshell.api
import ifcopenshell.geom
import ifcopenshell.util.element as uel
import ifcopenshell.util.placement as upl

API = ifcopenshell.api.run


class Bjelkehull:
    def _bjelke_lokal(self, el):
        """Bjelkens utstrekning i eget aksesystem (meter): x langs, y på tvers, z opp."""
        st = ifcopenshell.geom.settings()
        sh = ifcopenshell.geom.create_shape(st, el)
        v = np.array(sh.geometry.verts).reshape(-1, 3)
        return v.min(0), v.max(0)

    def bjelkehull(self, gid, avstand, form="rund", diameter=0.1, bredde=None, hoyde=None, senter=None):
        """avstand: fra bjelkens start til hullets senter (m). senter: hullets senter målt fra underkant bjelke (standard midt i)."""
        try:
            el = self.f.by_guid(gid)
        except RuntimeError:
            raise ValueError("Bjelken finnes ikke i prosjektet lenger") from None
        if not el.is_a("IfcBeam"):
            raise ValueError("Hull i bjelke virker på bjelker")
        if uel.get_pset(el, "ViddeArch_Bue"):
            return self._bjelkehull_bue(el, avstand, form, diameter, bredde, hoyde, senter)
        lo, hi = self._bjelke_lokal(el)
        L, H, B = hi[0] - lo[0], hi[2] - lo[2], hi[1] - lo[1]
        form = "firkant" if form == "firkant" else "rund"
        if form == "rund":
            d = float(diameter or 0)
            if d < 0.01:
                raise ValueError("Hullet er for lite (minst 10 mm)")
            bx, bz = d, d
        else:
            bx, bz = float(bredde or 0), float(hoyde or 0)
            if min(bx, bz) < 0.01:
                raise ValueError("Hullet er for lite (minst 10 mm)")
        x = lo[0] + float(avstand)
        zc = lo[2] + (float(senter) if senter not in (None, "") else H / 2)
        if x - bx / 2 < lo[0] + 0.01 or x + bx / 2 > hi[0] - 0.01:
            raise ValueError("Hullet må ligge inne på bjelken – flytt det lenger fra enden")
        if zc - bz / 2 < lo[2] + 0.005 or zc + bz / 2 > hi[2] - 0.005:
            raise ValueError("Hullet er større enn bjelkehøyden eller ligger utenfor profilet")

        def fn():
            from ifcopenshell.util.shape_builder import ShapeBuilder, V
            sb = ShapeBuilder(self.f)
            P = self.tilp
            ap = API("root.create_entity", self.f, ifc_class="IfcOpeningElement", name="Hull i bjelke")
            ap.PredefinedType = "OPENING"
            marg = 0.02
            # profilet ligger i bjelkens xz-plan og trekkes gjennom på tvers (lokal y); profilplanets andre akse peker ned (−z)
            if form == "rund":
                prof = sb.circle(center=V(0.0, 0.0), radius=P(bx / 2))
            else:
                prof = sb.rectangle(size=(P(bx), P(bz)), position=(P(-bx / 2), P(-bz / 2)))
            solid = sb.extrude(sb.profile(prof), magnitude=P(B + 2 * marg), position=V(P(x), P(lo[1] - marg), P(zc)),
                               position_x_axis=V(1.0, 0.0, 0.0), position_z_axis=V(0.0, 1.0, 0.0))
            API("geometry.assign_representation", self.f, product=ap, representation=sb.get_representation(self.body, [solid]))
            bm = upl.get_local_placement(el.ObjectPlacement)
            API("geometry.edit_object_placement", self.f, product=ap, matrix=bm, is_si=False)
            API("feature.add_feature", self.f, feature=ap, element=el)
            self._pset(ap, "ViddeArch_Hull", {"Art": "Bjelke", "Form": form, "Bredde": bx, "Hoyde": bz})
            return {"id": ap.GlobalId, "bjelke": gid}, {gid}
        return self.kjor(fn)

    def _bjelkehull_bue(self, el, avstand, form, diameter, bredde, hoyde, senter):
        """Hull i buet bjelke: avstanden måles langs buen fra bjelkens start; hullet går radielt gjennom bjelken."""
        import math
        b = uel.get_pset(el, "ViddeArch_Bue")
        st = ifcopenshell.geom.settings()
        v = np.array(ifcopenshell.geom.create_shape(st, el).geometry.verts).reshape(-1, 3)
        rr = np.hypot(v[:, 0], v[:, 1])
        rmin, rmax = float(rr.min()), float(rr.max())
        r = (rmin + rmax) / 2
        B = rmax - rmin
        H = float(v[:, 2].max() - v[:, 2].min())
        lengde = abs(float(b.get("Til") or 0) - float(b.get("Fra") or 0)) * r
        form = "firkant" if form == "firkant" else "rund"
        if form == "rund":
            bx = bz = float(diameter or 0)
        else:
            bx, bz = float(bredde or 0), float(hoyde or 0)
        if min(bx, bz) < 0.01:
            raise ValueError("Hullet er for lite (minst 10 mm)")
        a = float(avstand)
        if a - bx / 2 < 0.01 or a + bx / 2 > lengde - 0.01:
            raise ValueError("Hullet må ligge inne på bjelken – flytt det lenger fra enden")
        zc = float(v[:, 2].min()) + (float(senter) if senter not in (None, "") else H / 2)
        if zc - bz / 2 < v[:, 2].min() + 0.005 or zc + bz / 2 > v[:, 2].max() - 0.005:
            raise ValueError("Hullet er større enn bjelkehøyden eller ligger utenfor profilet")
        phi = a / r

        def fn():
            from ifcopenshell.util.shape_builder import ShapeBuilder, V
            sb = ShapeBuilder(self.f)
            P = self.tilp
            ap = API("root.create_entity", self.f, ifc_class="IfcOpeningElement", name="Hull i bjelke")
            ap.PredefinedType = "OPENING"
            marg = 0.02
            prof = sb.circle(center=V(0.0, 0.0), radius=P(bx / 2)) if form == "rund" else sb.rectangle(size=(P(bx), P(bz)), position=(P(-bx / 2), P(-bz / 2)))
            radial = (math.cos(phi), math.sin(phi), 0.0)
            tang = (-math.sin(phi), math.cos(phi), 0.0)
            start = (rmin - marg) * np.array(radial[:2])
            solid = sb.extrude(sb.profile(prof), magnitude=P(B + 2 * marg), position=V(P(start[0]), P(start[1]), P(zc)),
                               position_x_axis=V(*tang), position_z_axis=V(*radial))
            API("geometry.assign_representation", self.f, product=ap, representation=sb.get_representation(self.body, [solid]))
            bm = upl.get_local_placement(el.ObjectPlacement)
            API("geometry.edit_object_placement", self.f, product=ap, matrix=bm, is_si=False)
            API("feature.add_feature", self.f, feature=ap, element=el)
            self._pset(ap, "ViddeArch_Hull", {"Art": "Bjelke", "Form": form, "Bredde": bx, "Hoyde": bz})
            return {"id": ap.GlobalId, "bjelke": el.GlobalId}, {el.GlobalId}
        return self.kjor(fn)
