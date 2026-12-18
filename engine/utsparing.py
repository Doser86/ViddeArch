"""Utsparing og nisje i vegg (som Åpning-verktøyet i ArchiCAD): gjennomføring for rør/kanal/kabelbro, eller nisje med
valgt dybde fra den ene siden. Lages som IfcOpeningElement (OPENING / RECESS), så andre program ser hullet."""
import math

import numpy as np
import ifcopenshell.api
import ifcopenshell.util.placement as upl
import ifcopenshell.util.element as uel

API = ifcopenshell.api.run


class Utsparing:
    def utsparing(self, vegg_id, avstand, bredde, hoyde, underkant, form="rektangel", dybde=None, side="ute", navn=None):
        """avstand = senter langs veggaksen fra veggens start (m); underkant over gulv (m); form rektangel eller rund
        (bredde = diameter); dybde = None for gjennomgående, ellers nisjedybde fra side (ute/inne)."""
        if form not in ("rektangel", "rund"):
            raise ValueError("Formen må være rektangel eller rund")
        try:
            v = self.f.by_guid(vegg_id)
        except RuntimeError:
            raise ValueError("Veggen finnes ikke lenger") from None
        if not v.is_a("IfcWall"):
            raise ValueError("En utsparing må settes i en vegg")
        a = self._vegg_akse(v)
        if not a:
            raise ValueError("Fant ikke veggens akse")
        bredde, underkant = float(bredde), float(underkant or 0)
        hoyde = bredde if form == "rund" else float(hoyde)
        if bredde < 0.02 or hoyde < 0.02:
            raise ValueError("Utsparingen er for liten (minst 20 mm)")
        tykkelse, lengde = a[3] or 0.2, a[2]
        if bredde > lengde + 1e-6:
            raise ValueError("Utsparingen er bredere enn veggen")
        veggh = self._vegg_hoyde(v)
        if underkant < 0 or underkant + hoyde > veggh + 1e-6:
            raise ValueError(f"Utsparingen går utenfor veggen (veggen er {round(veggh * 1000)} mm høy)")
        nisje = dybde is not None and float(dybde) > 0 and float(dybde) < tykkelse - 1e-4
        if dybde is not None and float(dybde) <= 0:
            raise ValueError("Nisjedybden må være større enn null")
        avstand = max(bredde / 2, min(lengde - bredde / 2, float(avstand)))
        vm = upl.get_local_placement(v.ObjectPlacement)
        y0 = self._vegg_y0(v)

        def fn():
            from ifcopenshell.util.shape_builder import ShapeBuilder
            sb = ShapeBuilder(self.f)
            margin = 0.0 if nisje else 0.05
            d = float(dybde) if nisje else tykkelse + 2 * margin
            ap = API("root.create_entity", self.f, ifc_class="IfcOpeningElement", name=navn or ("Nisje" if nisje else "Utsparing"),
                     predefined_type="RECESS" if nisje else "OPENING")
            if form == "rund":
                r = self.tilp(bredde / 2)
                # sirkelen tegnes i veggens plan (x langs veggen, y opp) og ekstruderes på tvers av veggen (mot -y)
                profil = sb.circle(center=(r, r), radius=r)
                solid = sb.extrude(profil, magnitude=self.tilp(d))
                lok = np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1]], float)
                start_y = (y0 - margin) if not nisje or side == "ute" else (y0 + tykkelse - d)
                lok[0][3] = self.tilp(avstand - bredde / 2)
                lok[1][3] = self.tilp(start_y + d)
                lok[2][3] = self.tilp(underkant)
            else:
                profil = sb.rectangle(size=(self.tilp(bredde), self.tilp(d)))
                solid = sb.extrude(profil, magnitude=self.tilp(hoyde))
                lok = np.eye(4)
                start_y = (y0 - margin) if not nisje or side == "ute" else (y0 + tykkelse - d)
                lok[0][3], lok[1][3], lok[2][3] = self.tilp(avstand - bredde / 2), self.tilp(start_y), self.tilp(underkant)
            API("geometry.assign_representation", self.f, product=ap, representation=sb.get_representation(self.body, [solid]))
            API("geometry.edit_object_placement", self.f, product=ap, matrix=vm @ lok, is_si=False)
            API("feature.add_feature", self.f, feature=ap, element=v)
            self._pset(ap, "ViddeArch_Utsparing", {"Form": form, "Bredde": float(bredde), "Hoyde": float(hoyde), "Underkant": float(underkant),
                                                   "Dybde": float(d) if nisje else 0.0, "Side": side})
            return {"id": ap.GlobalId, "nisje": nisje}, {v.GlobalId, ap.GlobalId}
        return self.kjor(fn)

    def utsparing_data(self, el):
        d = uel.get_pset(el, "ViddeArch_Utsparing") or {}
        vert = next((r.RelatingBuildingElement for r in el.VoidsElements or []), None)
        senter = None
        if vert is not None:
            vm = upl.get_local_placement(vert.ObjectPlacement)
            om = upl.get_local_placement(el.ObjectPlacement)
            lok = np.linalg.inv(vm) @ om
            senter = self.tilm(lok[0][3]) + float(d.get("Bredde") or 0) / 2
        return {"form": d.get("Form") or "rektangel", "bredde": d.get("Bredde"), "hoyde": d.get("Hoyde"), "underkant": d.get("Underkant"),
                "dybde": (d.get("Dybde") or None) or None, "side": d.get("Side") or "ute", "vegg": vert.GlobalId if vert is not None else None,
                "avstand": senter, "nisje": el.PredefinedType == "RECESS"}

    def endre_utsparing(self, gid, bredde=None, hoyde=None, underkant=None, form=None, dybde="uendret", side=None):
        """Endrer mål og type på en utsparing/nisje: den bygges på nytt på samme sted i veggen."""
        try:
            el = self.f.by_guid(gid)
        except RuntimeError:
            raise ValueError("Utsparingen finnes ikke lenger") from None
        if not (el.is_a("IfcOpeningElement") and uel.get_pset(el, "ViddeArch_Utsparing")):
            raise ValueError("Dette er ikke en utsparing")
        d = self.utsparing_data(el)
        if not d["vegg"]:
            raise ValueError("Utsparingen står ikke i en vegg lenger")
        ny = {"bredde": float(bredde) if bredde is not None else d["bredde"], "hoyde": float(hoyde) if hoyde is not None else d["hoyde"],
              "underkant": float(underkant) if underkant is not None else d["underkant"], "form": form or d["form"],
              "dybde": d["dybde"] if dybde == "uendret" else (float(dybde) if dybde else None), "side": side or d["side"]}

        def fn():
            vegg = d["vegg"]
            API("root.remove_product", self.f, product=el)
            res, berort = self.utsparing(vegg, d["avstand"], ny["bredde"], ny["hoyde"], ny["underkant"], ny["form"], ny["dybde"], ny["side"])
            return {"id": res["id"], "erstattet": gid}, set(berort) | {gid}
        return self.kjor(fn)
