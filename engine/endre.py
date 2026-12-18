# ViddeArch – endre deler etter at de er plassert: bytte type (vegg, dekke, himling, dør, vindu) og endre mål på dører og
# vinduer (bredde, høyde, brystning, slagretning). Som i ArchiCAD: velg delen og endre i infoboksen.
import numpy as np
import ifcopenshell.api
import ifcopenshell.util.element as uel
import ifcopenshell.util.placement as upl

API = ifcopenshell.api.run
TYPEKLASSE = {"IfcWall": "IfcWallType", "IfcWallStandardCase": "IfcWallType", "IfcSlab": "IfcSlabType", "IfcCovering": "IfcCoveringType",
              "IfcDoor": "IfcDoorType", "IfcWindow": "IfcWindowType", "IfcColumn": "IfcColumnType", "IfcBeam": "IfcBeamType"}


class Endre:
    def typer_for(self, gid):
        """Typene som kan velges for delen (samme typeklasse)."""
        el = self.f.by_guid(gid)
        tk = TYPEKLASSE.get(el.is_a())
        if not tk:
            return {"typer": [], "aktiv": None}
        t = uel.get_type(el)
        return {"typer": [{"id": x.GlobalId, "navn": x.Name or ""} for x in self.f.by_type(tk)], "aktiv": t.GlobalId if t else None}

    def bytt_type(self, ids, type_id):
        try:
            ny = self.f.by_guid(type_id)
        except RuntimeError:
            raise ValueError("Typen finnes ikke i prosjektet lenger")
        deler = []
        for gid in ids:
            try:
                el = self.f.by_guid(gid)
            except RuntimeError:
                continue
            if TYPEKLASSE.get(el.is_a()) != ny.is_a():
                raise ValueError("Typen passer ikke til delen (f.eks. en dekketype på en vegg)")
            deler.append(el)
        if not deler:
            raise ValueError("Delen finnes ikke lenger")

        def fn():
            berort = set()
            for el in deler:
                gammel_tykk = None
                if el.is_a("IfcSlab") or el.is_a("IfcCovering"):
                    info = self._omriss_info(el) if hasattr(self, "_omriss_info") else None
                    gammel_tykk = float(info[0].Depth) if info else None
                API("type.assign_type", self.f, related_objects=[el], relating_type=ny)
                if el.is_a("IfcWall"):
                    # lagene følger den nye typen; veggen bygges på nytt med ny tykkelse
                    self._regenerer_vegg(el)
                    for rel in getattr(el, "HasOpenings", []) or []:
                        for fr in rel.RelatedOpeningElement.HasFillings or []:
                            berort.add(fr.RelatedBuildingElement.GlobalId)
                elif gammel_tykk is not None:
                    tykk = self.type_tykkelse(ny)
                    if tykk:
                        info = self._omriss_info(el)
                        solid = info[0]
                        ny_d = self.tilp(tykk)
                        # dekket: overkant står fast (ferdig gulv), så underkanten flyttes; himling: underkant står fast
                        m = upl.get_local_placement(el.ObjectPlacement).copy()
                        if el.is_a("IfcSlab"):
                            m[2][3] += gammel_tykk - ny_d
                        solid.Depth = ny_d
                        API("geometry.edit_object_placement", self.f, product=el, matrix=m, is_si=False)
                berort.add(el.GlobalId)
            return {"antall": len(deler), "type": ny.Name}, berort
        return self.kjor(fn)

    def _aapning_data(self, el):
        ap = el.FillsVoids[0].RelatingOpeningElement if getattr(el, "FillsVoids", None) else None
        vegg = ap.VoidsElements[0].RelatingBuildingElement if ap is not None and ap.VoidsElements else None
        if vegg is None:
            raise ValueError("Fant ikke veggen døren eller vinduet sitter i")
        vm = upl.get_local_placement(vegg.ObjectPlacement)
        am = upl.get_local_placement(ap.ObjectPlacement)
        lok = np.linalg.inv(vm) @ am
        s = 1.0 / self.tilp(1.0)
        bredde = float(el.OverallWidth or 0) * s
        hoyde = float(el.OverallHeight or 0) * s
        venstre = float(lok[0][3]) * s
        brystning = float(lok[2][3]) * s
        return vegg, venstre + bredde / 2, bredde, hoyde, brystning

    def endre_aapning(self, gid, bredde=None, hoyde=None, brystning=None, slag=None, avstand=None):
        """Endrer mål og slagretning på en dør eller et vindu. Delen bygges på nytt på samme sted med samme egenskaper."""
        el = self.f.by_guid(gid)
        if not (el.is_a("IfcDoor") or el.is_a("IfcWindow")):
            raise ValueError("Bare dører og vinduer kan endres her")
        vegg, midt, b0, h0, br0 = self._aapning_data(el)
        dor = el.is_a("IfcDoor")
        b = float(bredde) if bredde is not None else b0
        h = float(hoyde) if hoyde is not None else h0
        br = 0.0 if dor else (float(brystning) if brystning is not None else br0)
        if b < 0.3 or h < 0.3:
            raise ValueError("Åpningen er for liten (minst 300 × 300 mm)")
        a = self._vegg_akse(vegg)
        if a and b > a[2] - 0.01:
            raise ValueError("Åpningen er bredere enn veggen")
        vh = self._vegg_hoyde(vegg)
        if vh and br + h > vh + 1e-6:
            raise ValueError("Åpningen går over toppen av veggen – senk høyden eller brystningen")
        t = uel.get_type(el)
        ps = uel.get_psets(el) or {}
        felles = {k: v for k, v in (ps.get("Pset_DoorCommon" if dor else "Pset_WindowCommon") or {}).items() if k != "id"}
        egen_ps = {k: v for k, v in (ps.get("ViddeArch_Aapning") or {}).items() if k != "id"}
        egen = {"plassering": egen_ps.get("Plassering", "senter"), "brannklasse": felles.get("FireRating"), "lydklasse": felles.get("AcousticRating"),
                "uverdi": felles.get("ThermalTransmittance"), "ute": felles.get("IsExternal"), "tilgjengelig": felles.get("HandicapAccessible"),
                "felt": getattr(el, "PartitioningType", None), "apning": egen_ps.get("Apning"), "terskel": egen_ps.get("Terskel")}
        slag = slag or getattr(el, "OperationType", None) or "SINGLE_SWING_LEFT"
        merke, navn = el.Tag, el.Name
        mid = float(avstand) if avstand is not None else midt
        def fn():
            _r, b1 = self.slett([gid])
            res, b2 = self.aapning(vegg.GlobalId, mid, b, h, br, "dor" if dor else "vindu", t.GlobalId if t else None, slag, False, egen)
            ny = self.f.by_guid(res["id"])
            ny.Tag, ny.Name = merke, navn or ny.Name
            return res, set(b1) | set(b2)
        return self.kjor(fn)


class EndreTak:
    def tak_data(self, el):
        d = uel.get_pset(el, "ViddeArch_Tak") or {}
        if not d.get("Omriss"):
            return None
        pts = [list(map(float, q.split(","))) for q in d["Omriss"].split(";") if q]
        beh = uel.get_container(el)
        return {"taktype": d.get("Taktype", "saltak"), "vinkel": float(d.get("Vinkel", 30)), "tykkelse": float(d.get("Tykkelse", 0.3)),
                "utstikk": float(d.get("Utstikk", 0.5)), "fot": d.get("Fot"), "punkter": pts, "etasje": beh.GlobalId if beh else None,
                "gavler": [int(x) for x in str(d.get("Gavler") or "").split(",") if x.strip().lstrip("-").isdigit()]}

    def endre_tak(self, gid, **endring):
        """Bygger taket på nytt med nye innstillinger (taktype, vinkel, tykkelse, utstikk, fot eller omriss) – ett angre-steg."""
        el = self.f.by_guid(gid)
        d = self.tak_data(el)
        if d is None:
            raise ValueError("Dette taket ble laget i en eldre versjon og kan ikke endres; tegn det på nytt")
        for k, v in endring.items():
            if v is not None:
                d[k] = v
        if not d["etasje"]:
            raise ValueError("Fant ikke etasjen taket står i")
        if not (0 <= float(d["vinkel"]) < 80):
            raise ValueError("Takvinkelen må være mellom 0 og 80 grader")
        if float(d["tykkelse"]) <= 0:
            raise ValueError("Taket må ha en tykkelse over 0")

        def fn():
            _r, b1 = self.slett([gid])
            res, b2 = self.tak(d["punkter"], d["etasje"], d["taktype"], float(d["vinkel"]), float(d["tykkelse"]), float(d["utstikk"]), d["fot"], d.get("gavler"))
            return res, set(b1) | set(b2)
        return self.kjor(fn)
