"""Innstillinger for valgt del (som ArchiCADs innstillingsboks): høyder og plassering for alle deler – underkant og
overkant i forhold til etasjen, høyde/tykkelse der delen har en, og forskyvning. Endringene går gjennom de vanlige
funksjonene (flytt, vegghøyde, tak), så koblinger, åpninger og tilpasning til tak følger med."""
import numpy as np
import ifcopenshell.api
import ifcopenshell.geom
import ifcopenshell.util.element as uel
import ifcopenshell.util.representation as urep

API = ifcopenshell.api.run


class Innstillinger:
    def _bbox_z(self, el):
        st = ifcopenshell.geom.settings()
        st.set("use-world-coords", True)
        st.set("disable-opening-subtractions", True)
        v = np.asarray(ifcopenshell.geom.create_shape(st, el).geometry.verts, float).reshape(-1, 3)
        return float(v[:, 2].min()), float(v[:, 2].max())

    def _etasjekote_av(self, el):
        beh = uel.get_container(el)
        if beh is not None and beh.is_a("IfcBuildingStorey"):
            try:
                return float(self.etasje_kote(beh)), beh
            except Exception:
                return 0.0, beh
        return 0.0, None

    def _ekstrudering(self, el):
        body = urep.get_representation(el, "Model", "Body", "MODEL_VIEW")
        if not body:
            return None
        for it in body.Items:
            while it.is_a("IfcBooleanResult"):
                it = it.FirstOperand
            if it.is_a("IfcExtrudedAreaSolid"):
                d = it.ExtrudedDirection.DirectionRatios
                if abs(d[2]) > 0.99:
                    return it
        return None

    def hoydeinfo(self, gid):
        try:
            el = self.f.by_guid(gid)
        except RuntimeError:
            raise ValueError("Delen finnes ikke lenger") from None
        try:
            z0, z1 = self._bbox_z(el)
        except Exception:
            return {"kan": False}
        kote, beh = self._etasjekote_av(el)
        ut = {"kan": True, "underkant": round(z0 - kote, 4), "overkant": round(z1 - kote, 4), "hoyde": round(z1 - z0, 4),
              "etasje": beh.Name if beh is not None else "", "etasjekote": kote, "absUnderkant": round(z0, 4), "absOverkant": round(z1, 4)}
        # hva kan endres
        _mo = self.morph_data(gid) if hasattr(self, "morph_data") and el.is_a("IfcBuildingElementProxy") else None
        ut["hoydeEndres"] = el.is_a("IfcWall") or (el.is_a("IfcColumn") and self._ekstrudering(el) is not None) or el.is_a("IfcMember") or bool(_mo and not _mo["fri"])
        if el.is_a("IfcRoof") and hasattr(self, "tak_data") and self.tak_data(el):
            ut["takfot"] = self.tak_data(el).get("fot")
        return ut

    def sett_hoyder(self, gid, underkant=None, overkant=None, hoyde=None):
        """Setter underkant eller overkant (meter over etasjen) og/eller høyde. Delen flyttes loddrett; høyden endres
        for vegger, søyler og stendere."""
        info = self.hoydeinfo(gid)
        if not info.get("kan"):
            raise ValueError("Fant ikke høyden på denne delen")
        el = self.f.by_guid(gid)
        mo = self.morph_data(gid) if hasattr(self, "morph_data") and el.is_a("IfcBuildingElementProxy") else None
        if mo and not mo["fri"]:
            # morph: underkant og høyde er parametre – formen bygges på nytt
            uk = float(underkant) if underkant is not None else float(mo["underkant"] or 0.0)
            h = float(hoyde) if hoyde is not None else float(mo["hoyde"])
            if overkant is not None and underkant is None and hoyde is None:
                uk = float(overkant) - h
            elif overkant is not None:
                h = float(overkant) - uk
            res, b = self.endre_morph(gid, hoyde=h, underkant=uk)
            return {"id": gid, **self.hoydeinfo(gid)}, b
        if hoyde is not None:
            hoyde = float(hoyde)
            if hoyde <= 0.01:
                raise ValueError("Høyden må være større enn null")
            if not info.get("hoydeEndres"):
                raise ValueError("Høyden på denne delen styres av typen eller formen (f.eks. tykkelse på dekke og tak, eller trappens høyde)")

        def fn():
            berort = set()
            if hoyde is not None:
                if el.is_a("IfcWall"):
                    res, b2 = self.sett_vegghoyde(gid, hoyde)
                    berort |= set(b2)
                else:
                    ex = self._ekstrudering(el)
                    if ex is None:
                        raise ValueError("Høyden på denne delen kan ikke endres her")
                    ex.Depth = self.tilp(hoyde)
                    berort.add(gid)
            ny = self.hoydeinfo(gid)
            dz = 0.0
            if underkant is not None:
                dz = float(underkant) - ny["underkant"]
            elif overkant is not None:
                dz = float(overkant) - ny["overkant"]
            if abs(dz) > 1e-6:
                td = self.tak_data(el) if el.is_a("IfcRoof") and hasattr(self, "tak_data") else None
                if td and td.get("fot") is not None:
                    # taket bygges med ny takfot, så senere endringer (vinkel, utstikk) beholder høyden
                    res, b2 = self.endre_tak(gid, fot=float(td["fot"]) + dz)
                else:
                    res, b2 = self.flytt([gid], 0.0, 0.0, dz)
                berort |= set(b2)
                if isinstance(res, dict) and res.get("id"):
                    gid_ny = res["id"]
                    if gid_ny != gid:
                        return {"id": gid_ny, **self.hoydeinfo(gid_ny)}, berort | {gid_ny}
            berort.add(gid)
            return {"id": gid, **self.hoydeinfo(gid)}, berort
        return self.kjor(fn)
